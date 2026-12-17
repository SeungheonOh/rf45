"""Dowel installation and inspection limits in mm, not retailer guarantees."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Dowel:
    diameter: int
    length: int
    datum_z: float
    from_top: bool = False
    assortment: str = ""

    @property
    def sku(self):
        if self.assortment:
            return f"{self.assortment}/{self.diameter}x{self.length}"
        return f"MSHHM{self.diameter}-{self.length}"

    @property
    def min_od(self):
        return self.diameter - {2: .010, 4: .012}[self.diameter]

    @property
    def reference_od(self):
        return (self.diameter + self.min_od)/2

    @property
    def length_tol(self):
        return .1 if self.length <= 6 else .2

    def ends(self, deviation=0, placement=0):
        length = self.length + deviation
        bottom = self.datum_z + placement - (length if self.from_top else 0)
        return bottom, bottom + length

    def envelope(self):
        return self.ends(self.length_tol, -.05)[0], self.ends(self.length_tol, .05)[1]

    def full_land(self):
        return self.ends(-self.length_tol, .05)[0]+.3, self.ends(-self.length_tol, -.05)[1]-.3


pins = {
    "C_input_pin": Dowel(2, 6, 70.70),
    "C_output_pin": Dowel(2, 6, 79.29, True),
    "C_park_stop": Dowel(2, 8, 70.80),
    "C_spring_base_pin": Dowel(2, 6, 76.85, True),
    "C_spring_cam_pin": Dowel(2, 6, 72.70),
    "C_fulcrum": Dowel(4, 10, 70.95),
    "C_spindle": Dowel(4, 15, 85.15, True),
}
