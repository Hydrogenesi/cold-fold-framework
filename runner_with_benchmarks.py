"""PhoenixEngine Unified Runner with Dragon Engine Benchmarks"""
class DragonEngine:
    G0 = 1
    N = 3
    Ma = 2_524_204

    @classmethod
    def run(cls, deg):
        deg = max(0.0, min(71.0, float(deg)))
        if deg <= 61:
            exp = -34.79 + (deg / 61) * 70.79
            phase = 'FORWARD'
        else:
            reverse_frac = (deg - 61) / 10
            exp = 36 - reverse_frac * 70.79
            phase = 'REVERSE'

        return {
            'degree': round(deg, 3),
            'phase': phase,
            'G0': cls.G0,
            'N': cls.N,
            'Ma': cls.Ma,
        }

if __name__ == "__main__":
    print("Dragon Engine ready")
    for deg in [0, 19, 44, 61, 71]:
        result = DragonEngine.run(deg)
        print(f"  Deg {deg}: {result['phase']}")
