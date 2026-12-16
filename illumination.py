"""Image-plane irradiance estimates for the Toyo Ø82 fit study, in mm."""
import argparse
import base64
import csv
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

from embreex import mesh_construction, rtcore_scene
import numpy as np

from mechanism import OUT, back, extension, lens, subject, travel


folder = OUT/"M65_sleeve"
stops = (16,11,4)
distances = (10000,5000,3000,2000,1500,1200,1000,900,800,750,700,650,600,550,500)
strokes = sorted({*np.linspace(0,travel,15),*(extension(value) for value in distances if value>subject(travel))})
width,height = back.frame_width/2,back.frame_height/2
step = .125
tips = (width-.05,height-.05)
sites = {"centre":(0,0),"side":(tips[0],0),"top":(0,tips[1]),"upper_diagonal":(tips[1],tips[1]),
         "diagonal90":(.90*tips[0],.90*tips[1]),"diagonal95":(.95*tips[0],.95*tips[1]),"corner":tips}
layers = ("B_Toyo_frame","B_dark_chamber","A_light_sleeve","A_female_M65x1_envelope","A_male_M65x1_envelope")
cases = ("installed","helicoid")


def export_meshes(directory,source=folder):
    from audit import read_parts
    from vtk.util.numpy_support import vtk_to_numpy
    parts = read_parts(source/"Toyo.step")
    extra = tuple(name for name in parts if name.startswith(
        ("C_saddle","D_upper_arm","D_lower_arm","D_gap_seal","B_flange_insert","A_outer_gauge","A_M3_")))
    for key in layers+(extra if source!=folder else ()):
        mesh = parts[key].Solids()[0].toVtkPolyData(.001,.045,True)
        vertices = vtk_to_numpy(mesh.GetPoints().GetData()).astype(np.float32)
        faces = vtk_to_numpy(mesh.GetPolys().GetData()).reshape(-1,4)
        assert np.all(faces[:,0]==3)
        np.savez(directory/(key+".npz"),points=vertices,faces=faces[:,1:].astype(np.int32))


def load_scene(directory):
    global scene,barrel
    scene,barrel = rtcore_scene.EmbreeScene(),rtcore_scene.EmbreeScene()
    for key in layers:
        assert (directory/(key+".npz")).exists()
    for path in sorted(directory.glob("[ABCD]_*.npz")):
        with np.load(path) as mesh:
            mesh_construction.TriangleMesh(scene,mesh["points"],mesh["faces"])
            if path.stem=="A_male_M65x1_envelope":
                mesh_construction.TriangleMesh(barrel,mesh["points"],mesh["faces"])


def pupils(count):
    radii_squared = (lens.pupil_f4_diameter*2/np.asarray(stops))**2
    area = np.diff(radii_squared,prepend=0.)
    fraction = (np.arange(count)+.5)/count
    radii = np.sqrt(radii_squared[:,None]-area[:,None]*(1-fraction)).ravel()
    angle = np.arange(len(radii))*math.pi*(3-math.sqrt(5))
    points = np.column_stack((radii*np.cos(angle),np.zeros_like(angle),radii*np.sin(angle)))
    return points.astype(np.float32),area


def visible(optics,start,direction,limit):
    return optics.run(start,direction,dists=float(limit),query="OCCLUDED")==-1


def integrate(points,advance,count):
    pupil,area = pupils(count)
    distance = lens.pupil_at_infinity+advance
    limit = (lens.register-lens.rear_projection+advance)/distance
    pupil[:,1] = distance
    data = np.empty((3,len(stops),len(points)))
    batch = max(1,300000//len(pupil))
    for offset in range(0,len(points),batch):
        film = points[offset:offset+batch]
        start = np.repeat(film,len(pupil),axis=0)
        rays = (pupil[None,:,:]-film[:,None,:]).reshape(-1,3)
        weights = (1+(rays[:,0]**2+rays[:,2]**2)/distance**2)**-2
        start += rays*(.001/distance)
        masks = [visible(optics,start,rays,limit-.001/distance) for optics in (scene,barrel)]
        assert not np.any(masks[0]&~masks[1])
        for index,mask in enumerate([*masks,1.]):
            sums = (weights*mask).reshape(len(film),len(stops),count).mean(axis=2,dtype=np.float64)
            data[index,:,offset:offset+len(film)] = (sums*area).cumsum(axis=1).T
    data[:2] /= data[2]
    data[2] /= (lens.pupil_f4_diameter*2/np.asarray(stops)[:,None])**2
    return data


def grid(spacing):
    horizontal = np.arange(spacing/2,width,spacing)
    vertical = np.arange(spacing/2,height,spacing)
    xpos,zpos = np.meshgrid(horizontal,vertical)
    assert np.allclose(np.array(xpos.shape)*spacing,[height,width])
    return np.column_stack((xpos.ravel(),np.zeros(xpos.size),zpos.ravel())).astype(np.float32)


def compute(index,directory,spacing=step,rings=512):
    advance = strokes[index]
    grid_data = integrate(grid(spacing),advance,rings)
    probes = np.array([(horizontal,0,vertical) for horizontal,vertical in sites.values()],np.float32)
    probe_data = integrate(probes,advance,16384)
    assert np.all(probe_data[:2,:,0]==1)
    maps = grid_data.reshape(3,len(stops),round(height/spacing),round(width/spacing)).astype(np.float32)
    np.savez(directory/f"grid_{index}.npz",maps=maps,probes=probe_data)
    position = stops.index(16)
    print(f"{advance:6.3f} mm   f/16 corner {probe_data[0,position,-1]:.4f}   "
          f"mean {maps[0,position].mean():.4f}   half or less {(maps[0,position]<=.5).mean():.4f}",flush=True)


def run(directory,jobs,source=folder):
    directory.mkdir(parents=True,exist_ok=True)
    export_meshes(directory,source)
    with ProcessPoolExecutor(max_workers=jobs,initializer=load_scene,initargs=(directory,)) as pool:
        tasks = [pool.submit(compute,index,directory) for index in range(len(strokes))]
        for task in tasks:
            task.result()


def natural(horizontal,vertical,distance,stop):
    radius = lens.pupil_f4_diameter*2/stop
    offset = distance**2+horizontal**2+vertical**2-radius**2
    root = np.sqrt(offset**2+4*radius**2*distance**2)
    return 2*distance**2*(radius**2+distance**2)/(root*(root+offset))


def verify(directory,source=folder):
    load_scene(directory)
    with (source/"field.csv").open() as stream:
        checks = [row for row in csv.DictReader(stream) if row["back"]=="Toyo" and row["f_number"]=="16"]
    largest_change = 0.
    for row in checks:
        advance = float(row["extension_mm"])
        film = np.array([[float(row["x_mm"]),0,float(row["z_mm"])]],np.float32)
        value = integrate(film,advance,1024)[0,0,0]
        largest_change = max(largest_change,abs(value-int(row["clear"])/int(row["samples"])))
    assert largest_change<.04,largest_change
    trials = []
    for index in (0,strokes.index(extension(1000)),len(strokes)-1):
        advance = strokes[index]
        sample = grid(.5)
        coarse = integrate(sample,advance,256)
        saved = np.load(directory/f"grid_{index}.npz")
        fine = saved["maps"]
        distance = lens.pupil_at_infinity+advance
        locations = grid(step).astype(float)
        for position,stop in enumerate(stops):
            cosine = natural(locations[:,0],locations[:,2],distance,stop)
            expected = cosine*distance**2/(distance**2+(lens.pupil_f4_diameter*2/stop)**2)
            assert np.max(abs(fine[2,position].ravel()-expected))<.0002
            assert abs(coarse[0,position].mean()-fine[0,position].mean())<.001
        quadrant = sample[::17]
        rotated = np.concatenate([quadrant*np.array(sign,np.float32)
                                  for sign in ((1,1,1),(1,1,-1),(-1,1,1),(-1,1,-1))])
        symmetry = integrate(rotated,advance,512)[0].reshape(len(stops),4,-1)
        variation = np.ptp(symmetry,axis=1)
        assert variation.max()<.04,variation.max()
        trials.append({"extension_mm":round(advance,5),
                       "mean_transmission_change_pp":round(100*max(abs(coarse[0].mean(axis=1)-fine[0].mean(axis=(1,2)))),5),
                       "largest_quadrant_spread_pp":round(100*variation.max(),4)})
    return {"resolution_tests":trials,"reference_f16_max_difference_pp":round(largest_change*100,4),
            "reference_points":len(checks)}


def loss(value):
    return round(100*(1-float(value)),5)


def ev(value):
    return round(-math.log2(float(value)),5) if 0<value<1 else (0 if value>=1 else None)


def record(field,probes,illumination,corner_illumination):
    transmission = field.astype(float)
    mean = float(transmission.mean())
    combined = transmission*illumination
    power = combined.sum()/illumination.sum(dtype=float)
    result = {"corner_loss_pct":loss(probes[-1]),"corner_ev":ev(probes[-1]),
              "frame_mean_loss_pct":loss(mean),"frame_mean_ev":ev(mean),
              "one_stop_area_pct":round(100*(field<=.5).mean(),5),
              "near_black_area_pct":round(100*(field<=.01).mean(),5),
              "uniform_scene_flux_loss_pct":loss(power),
              "lens_est_corner_ev":ev(corner_illumination),
              "combined_corner_ev":ev(corner_illumination*probes[-1]),
              "combined_corner_loss_pct":loss(corner_illumination*probes[-1]),
              "combined_mean_loss_pct":loss(combined.mean()),
              "combined_one_stop_area_pct":round(100*(combined<=.5).mean(),5),
              "combined_near_black_area_pct":round(100*(combined<=.01).mean(),5)}
    for key,value in zip(sites,probes):
        if key!="corner":
            result[key+"_loss_pct"] = loss(value)
    return result


def baseline(directory=folder):
    page = (directory/"illumination.html").read_text()
    reference,_ = json.JSONDecoder().raw_decode(page.split("const model=",1)[1])
    assert reference["stops"]==list(stops) and reference["pitch"]==step
    old_maps = zlib.decompress(base64.b64decode(reference["maps"]))
    paths = reference.get("paths",cases)
    assert paths[0]=="installed"
    values = np.frombuffer(old_maps,dtype=np.uint8).reshape(len(strokes),len(stops),len(paths),reference["rows"],reference["cols"])
    return reference["frames"],values[:,:,0]


def build_report(directory,target=folder):
    rows,frames,encoded = [],[],[]
    prior_runs = {}
    if target!=folder:
        prior_runs["original"] = baseline()
    if target.name=="M65_nuts":
        prior_runs["split"] = baseline(OUT/"M65_split")
    for index,advance in enumerate(strokes):
        focus = None if not advance else round(subject(advance)/1000,5)
        distance = lens.pupil_at_infinity+advance
        saved = np.load(directory/f"grid_{index}.npz")
        maps,probes = saved["maps"],saved["probes"]
        frame = {"focus":focus,"extension":round(advance,5),"distance":distance,"iris":[]}
        for position,stop in enumerate(stops):
            aperture = {"radius":lens.pupil_f4_diameter*2/stop}
            illumination = maps[2,position].astype(float)/probes[2,position,0]
            for case,name in enumerate(cases):
                field = maps[case,position]
                numbers = record(field,probes[case,position],illumination,natural(*tips,distance,stop))
                rows.append({"path":name,"f_number":stop,"distance_from_film_m":focus or "infinity",
                             "extension_mm":frame["extension"],**numbers})
                aperture[name] = numbers
                encoded.append(np.rint(255*np.sqrt(field)).astype(np.uint8).tobytes())
            for name,(original,old_maps) in prior_runs.items():
                prior = original[index]
                assert prior["extension"]==frame["extension"] and prior["distance"]==distance
                assert old_maps[index,position].shape==field.shape
                aperture[name] = prior["iris"][position]["installed"]
                rows.append({"path":name,"f_number":stop,"distance_from_film_m":focus or "infinity",
                             "extension_mm":frame["extension"],**aperture[name]})
                encoded.append(old_maps[index,position].tobytes())
            frame["iris"].append(aperture)
        frames.append(frame)
    with (target/"illumination.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    stats = {"stops":stops,"frames":frames,"cols":round(width/step),"rows":round(height/step),
             "pitch":step,"maps":base64.b64encode(zlib.compress(b"".join(encoded),9)).decode("ascii")}
    stats["paths"] = [*cases,*prior_runs]
    template = Path(__file__).with_name("illumination.html.in").read_text()
    assert template.count("OPTICAL_DATA")==1
    (target/"illumination.html").write_text(template.replace("OPTICAL_DATA",json.dumps(stats,separators=(",",":"))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    with TemporaryDirectory() as scratch:
        directory = Path(scratch)
        run(directory,args.jobs)
        print(verify(directory))
        build_report(directory)


if __name__=="__main__":
    main()
