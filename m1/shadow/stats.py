"""m1/shadow/stats.py — binomial statistics for the shadow report.

Implements exact binomial bounds as specified in CONSENSUS.md section 2.3:
upper = 1 - 0.05^(1/n) at zero errors, else solve the binomial CDF.
"""
import math


def binomial_upper_at_zero(n, alpha=0.05):
    """One-sided 95% upper bound when k=0 successes in n trials.

    upper = 1 - alpha^(1/n)

    Verified: 0/40 -> 7.2158%, 0/149 -> 1.9905%, 0/299 -> 0.9969%
    """
    if n <= 0:
        return 1.0
    return 1.0 - alpha ** (1.0 / n)


def binomial_lower(k, n, alpha=0.05):
    """One-sided 95% exact binomial lower bound on p given k successes in n.

    Uses the Clopper-Pearson method: solve for p where
    sum_{i=k}^{n} C(n,i) * p^i * (1-p)^(n-i) = alpha

    For the lower bound, we use the beta distribution relationship:
    lower = Beta.ppf(alpha, k, n - k + 1)

    When k=0, lower = 0.
    """
    if k <= 0:
        return 0.0
    if k >= n:
        return alpha ** (1.0 / n)

    # Clopper-Pearson lower bound using incomplete beta function
    # B(alpha; k, n-k+1) where B is the inverse of the regularized
    # incomplete beta function
    return _beta_ppf(alpha, k, n - k + 1)


def binomial_upper(k, n, alpha=0.05):
    """One-sided 95% exact binomial upper bound on p given k successes in n.

    Clopper-Pearson: upper = Beta.ppf(1-alpha, k+1, n-k)
    When k=n, upper = 1.
    When k=0, upper = 1 - alpha^(1/n).
    """
    if k <= 0:
        return binomial_upper_at_zero(n, alpha)
    if k >= n:
        return 1.0
    return _beta_ppf(1.0 - alpha, k + 1, n - k)


def _beta_ppf(q, a, b):
    """Approximate inverse of the regularized incomplete beta function.

    Uses Newton's method on the regularized incomplete beta function.
    Good enough for the sample sizes we work with (n < 1000).
    """
    if q <= 0:
        return 0.0
    if q >= 1:
        return 1.0
    if a <= 0 or b <= 0:
        return 0.5

    # Initial guess from normal approximation
    mu = a / (a + b)
    var = a * b / ((a + b) ** 2 * (a + b + 1))
    if var > 0:
        sigma = math.sqrt(var)
        # Inverse normal approximation
        x = mu + sigma * _norm_ppf(q)
        x = max(1e-10, min(1.0 - 1e-10, x))
    else:
        x = mu

    # Newton iterations
    for _ in range(100):
        fx = _reg_beta(x, a, b) - q
        if abs(fx) < 1e-12:
            break
        # Derivative is the beta density
        pdf = _beta_pdf(x, a, b)
        if pdf < 1e-30:
            break
        x = x - fx / pdf
        x = max(1e-15, min(1.0 - 1e-15, x))

    return x


def _norm_ppf(q):
    """Approximate inverse normal CDF (Abramowitz & Stegun 26.2.23)."""
    if q <= 0:
        return -6.0
    if q >= 1:
        return 6.0
    if q < 0.5:
        return -_norm_ppf(1 - q)
    t = math.sqrt(-2 * math.log(1 - q))
    c0, c1, c2 = 2.515517, 0.802853, 0.010328
    d1, d2, d3 = 1.432788, 0.189269, 0.001308
    return t - (c0 + c1 * t + c2 * t ** 2) / (1 + d1 * t + d2 * t ** 2 + d3 * t ** 3)


def _reg_beta(x, a, b):
    """Regularized incomplete beta function I_x(a, b) via continued fraction."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0

    # Use the symmetry relation if needed
    if x > (a + 1) / (a + b + 2):
        return 1.0 - _reg_beta(1.0 - x, b, a)

    # Log of the prefix: x^a * (1-x)^b / (a * B(a,b))
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    prefix = math.exp(a * math.log(x) + b * math.log(1.0 - x) - lbeta) / a

    # Lentz's continued fraction
    f = 1.0
    c = 1.0
    d = 1.0 - (a + b) * x / (a + 1)
    if abs(d) < 1e-30:
        d = 1e-30
    d = 1.0 / d
    f = d

    for m in range(1, 200):
        # Even step
        num = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        d = 1.0 + num * d
        if abs(d) < 1e-30:
            d = 1e-30
        d = 1.0 / d
        c = 1.0 + num / c
        if abs(c) < 1e-30:
            c = 1e-30
        f *= d * c

        # Odd step
        num = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        d = 1.0 + num * d
        if abs(d) < 1e-30:
            d = 1e-30
        d = 1.0 / d
        c = 1.0 + num / c
        if abs(c) < 1e-30:
            c = 1e-30
        delta = d * c
        f *= delta
        if abs(delta - 1.0) < 1e-12:
            break

    return prefix * f


def _beta_pdf(x, a, b):
    """Beta distribution PDF."""
    if x <= 0 or x >= 1:
        return 0.0
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    return math.exp((a - 1) * math.log(x) + (b - 1) * math.log(1 - x) - lbeta)
