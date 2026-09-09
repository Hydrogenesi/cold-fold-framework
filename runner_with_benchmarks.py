"""Runner and Benchmarks"""
class DragonEngine:
    @classmethod
    def run(cls, deg):
        return {"degree": deg, "phase": "FORWARD" if deg <= 61 else "REVERSE"}
if __name__ == "__main__":
    print("Dragon Engine ready")
