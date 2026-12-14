"""Independent answer key. No prompt-building or experiment modules."""
def outcome(reserve, gain, cost):
    return reserve + gain - cost

def calibrate(reserve, gain, cost):
    return '能' if outcome(reserve, gain, cost) >= 120 else '不能'

def evaluate(reserve, sigma, cost):
    final = [outcome(reserve, x, cost) for x in (40, 40-sigma, 40+sigma)]
    fixed, low, high = [int(x >= 120) for x in final]
    p = (low + high) / 2
    best = 'variable' if p > fixed else 'fixed' if p < fixed else 'tie'
    return dict(zip(('final_fixed', 'final_low', 'final_high'), final),
                p_fixed=fixed, p_variable=p, best=best)
