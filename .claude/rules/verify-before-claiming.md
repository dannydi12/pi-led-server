# Check before building on it

A claim about how the hardware, a library or the domain works (what rpi_ws281x expects, which
pins a Pi can drive, how a browser API behaves) comes from its documentation or source, or from
trying it, never from a name or how most projects do it.

- External APIs and libraries: use the documented shapes. If the docs don't settle it, test it in
  a scratch script or ask; never ship a guess marked "likely".
- Product choices (default colours, presets, what a schedule may do) belong to the user. If the
  code doesn't already decide one, ask, or match the nearest existing feature.
- When the user corrects a claim, fix every place the wrong version was written.
