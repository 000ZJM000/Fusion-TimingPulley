# HTD verification sources

## ISO H nominal profile

The revised H3M, H5M, H8M, H14M and H20M solver derives the groove from [ISO 13050:2022](https://www.iso.org/standard/82453.html), §9.2.3–9.2.4, Figure 11 and Tables 9, 14–16. The published table gives the nominal design geometry, not the dimensions of every commercial CAD model. H2M does not appear in ISO's H profile designations; the 2M reference and arbitrary-pitch defaults remain non-ISO.

The solver uses the table's tooth-count bin to select nominal depth, arc-center offset, root radius, flank angle, and tip radius. The groove floor consists of symmetric arcs joined by a flat span when the table offset is nonzero. The flanks and tip fillets are tangent. The outside diameter applies the tooth-count-dependent chordal correction separately.

## Supplier CAD comparison

Motedis lists the files below in its [CAD Downloads](https://www.motedis.com/en/cad-database?page=16).

| Model | Source archive | Section | CAD OD / depth (mm) | ISO OD / depth (mm) | ISO max / RMS (mm) | Prior max / RMS (mm) |
| --- | --- | --- | --- | --- | --- | --- |
| H3M 48T | [48T pulley](https://www.motedis.com/shop/products_files/Motedis_TP-HTD3M-9-48T-8B.zip) | Y = 12 mm | 45.070 / 1.219 | 45.07462 / 1.219 | 0.00233 / 0.00190 | 0.05880 / 0.02742 |
| H3M 24T | [24T toothed idler](https://www.motedis.com/shop/products_files/Motedis_IW-3M-9-24T-5B-WB.zip) | Y = 7 mm | 22.160 / 1.27996 | 22.15631 / 1.179 | 0.15745 / 0.07350 | 0.13773 / 0.03783 |

The original STEP files are in `raw_htd/`. Open CASCADE (via OCP) sectioned the solid through the toothed band normal to the shaft. The section was centered on the CAD rotation axis, without diameter fitting or rescaling. A single phase within one tooth pitch was optimized; the reported values are symmetric nearest-neighbor distances after sampling each trimmed CAD/generator curve at 160 parameter values, not exact continuous Hausdorff bounds. The 48T section agrees closely with the nominal reconstruction. The idler gives four exterior edges per tooth rather than eight and its deeper groove is not the table's nominal design; it demonstrates why a supplier model need not establish a standard.

For H20M the [Raydafon dimensional catalog](https://www.raydafon-gearbox.com/htd-std-pulley-20m.html) independently lists an outside diameter of 212.13 mm for 34 teeth (matches nominal ISO to catalog precision). It does not supply a public STEP tooth cross-section. The [TransDrive catalog](https://meggroup.com.au/wp-content/imported/media/meg/media/file/TransDrive_Timing_Belt_Catalogue.pdf#page=22) gives HTD 2M belt-tooth dimensions rather than the pulley groove; these are not interchangeable specifications. No qualified H2M or H20M CAD cross-section verified here.

