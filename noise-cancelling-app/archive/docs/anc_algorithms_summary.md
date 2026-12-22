# Active Noise Cancelling (ANC) Algorithms Summary

This document summarizes openly available active noise cancelling algorithms suitable for the MacBook + Android phone setup.

## 1. Overview of Algorithms

The following algorithms are widely used in Active Noise Control (ANC) and are available in open-source libraries like `padasip`.

### Least Mean Squares (LMS)
- **Description**: The most basic adaptive filtering algorithm. It updates filter weights to minimize the mean square error.
- **Pros**: Very low computational complexity.
- **Cons**: Slow convergence, sensitive to the scaling of the input signal.

### Normalized Least Mean Squares (NLMS)
- **Description**: A variant of LMS that normalizes the power of the input signal.
- **Pros**: More stable than LMS when input signal power varies; faster convergence than basic LMS.
- **Cons**: Still may be slow for highly non-stationary noise.

### Recursive Least Squares (RLS)
- **Description**: Minimizes a weighted linear least squares cost function relating to the input signals.
- **Pros**: Extremely fast convergence.
- **Cons**: High computational complexity ($O(N^2)$ where $N$ is filter length); can be numerically unstable in fixed-point implementations.

### Affine Projection (AP)
- **Description**: An intermediate algorithm between NLMS and RLS. It uses multiple past input vectors to update the weights.
- **Pros**: Faster convergence than NLMS, especially for correlated signals (like speech/music); lower complexity than RLS.
- **Cons**: More complex than NLMS.

### Filtered-x LMS (FxLMS)
- **Description**: The industry standard for ANC. It accounts for the "secondary path" (the transfer function between the noise-cancelling speaker and the error microphone).
- **Pros**: Essential for stable ANC in physical geometries where the speaker-to-mic path is significant.
- **Cons**: Requires an estimate of the secondary path impulse response.

## 2. Applicability to Current Geometry

Our setup involves:
- **Noise Source**: Android phone (playing controlled noise).
- **Controller/Output**: MacBook (processing and playing anti-noise).
- **Error Mic**: MacBook's internal microphone.

Given the MacBook's processing power, **RLS** and **AP** are viable options despite their higher complexity compared to LMS. **NLMS** remains a solid baseline.

## 3. Implementation Recommendation

We will use the `padasip` library to provide standardized implementations of:
- **NLMS** (as a robust baseline)
- **RLS** (for fastest convergence)
- **AP** (as a high-performance alternative to NLMS)

For "path-aware" scenarios, we will continue to leverage the secondary path estimation logic already present in the repository, potentially integrating it with these standard filters.
