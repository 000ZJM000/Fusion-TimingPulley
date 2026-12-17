# Nominal groove drawing cross-check

Dimensional checks in `tests/test_nominal_verification.py` measure the generated
geometry, not just the source parameter table. They distinguish sharp datum
intersections, tangent points, and the actual outer-circle land.

- **T2.5, T5, T10, T20**: [TransDrive Timing Belt Catalogue, PDF p. 62](https://meggroup.com.au/wp-content/imported/media/meg/media/file/TransDrive_Timing_Belt_Catalogue.pdf#page=62)
  gives N-profile opening width, minimum root depth, half flank angle 25 degrees
  and separate root (`rb`) and tip (`rt`) radii. The root is taken at its listed
  maximum. Do not swap those radii. The G&G 20T T5 and T10 CAD also have the listed
  root/tip ordering but use a different flank angle and outside diameter, so they
  must not be treated as a direct full-profile tolerance check of TransDrive N.
- **AT5, AT10, AT20**: [TLDrive's AT table and diagram](https://teliandrive.com/products/synchronous-timing-pulley-tooth-profiles-guide/)
  gives the groove dimensions and both rounding radii. Compare the diagram rather
  than relying on the wording of the HTML column label: the same 2.70/5.40 mm
  datum is explicitly at the bottom in the [MISUMI AT5/AT10 diagram, PDF p. 1](https://us.misumi-ec.com/pdf/fa/2019/2019_US_1384-1386.pdf#page=1).
  The pitch-to-outside diameter offset is from [ContiTech pp. 23-24, tables 21-23](https://www.tyma.eu/pdf/contitech-conti-synchrodrive-de-en.pdf#page=23).
  This combination is a reference geometry, not an exact duplicate of any given
  stock part. In particular, the MISUMI table uses offsets 1.24/1.89 mm,
  versus ContiTech's 1.22/1.82 mm for AT5/AT10.
- **MXL, XL, L, H, XH, XXH**: [ISO 5294:2012, Figure 2 and Table 2](https://preview.sist.si/sist-preview/56003/86677ea4519e4cecb685f0db6a2f74f6/ISO-5294-2012.pdf)
  confirm the metric straight-sided nominal data and that the groove width
  uses the extrapolated sharp intersections at the floor. The model takes
  the permitted maximum bottom fillet. ISO also provides an involute option;
  do not compare a CAD model of that option as a straight-sided part.
- **RPP3M, RPP5M, RPP8M, RPP14M**: [ISO 13050:2022](https://www.iso.org/standard/82453.html)
  Figure 17 and Tables 18, 23, 24 specify the local frame and floor radius.
  The new local-frame reconstruction projects the flanks into the frame at XA
  with angle atan2(YB, XB), intersects the normal-offset locus for RD with
  the groove centerline, and solves for a tangent tip blend against the actual
  OD. The tabulated shoulder coordinates are reported alongside the solved
  coordinates: their differences are not a pass/fail certificate. For a full
  manufacturing check the specified tolerance bands and blending zone would
  also have to be measured. Test: tests/test_rpp_verification.py.
- [ISO 17396:2024](https://www.iso.org/standard/88593.html) is the relevant ISO
  family standard for metric T and AT. Verifying a supplier's dimensions above
  does not establish compliance with this standard or its tolerance bands.
