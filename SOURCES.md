# Data sources and attribution

The research used two fixed releases. Obtain data and terms directly from the providers. No raw InSAR archives, individual displacement histories, per-site identifiers, per-site coordinate arrays, training packages or model weights are included. The metadata contains the source grids and the registered rectangles needed to enforce spatial boundaries.

## North China Plain

Zhou Wu (2026). [InSAR deformation time series in the North China Plain during 2015–2025](https://doi.org/10.6084/m9.figshare.33170795.v1). Figshare, version 1. The [DataCite record](https://api.datacite.org/dois/10.6084/m9.figshare.33170795.v1) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [Figshare API record](https://api.figshare.com/v2/articles/33170795/versions/1) has an empty license field. Verify the version and terms before redistribution. See the [associated GRL study](https://doi.org/10.1029/2026GL126031) and [processing method](https://doi.org/10.1016/j.rse.2025.115226).

The source file was `InSAR_Deformation.zip` (271,938,251 bytes, provider MD5 `b3f955e0658d0b0ed9f094388ef1b009`). Monthly vertical estimates were assigned to month ends, cropped to the registered research core and converted to 90-day increments for a historical analysis. Month ends are a modeling convention. The source registration gives 6 December 2026 for version 1. The month in the file name does not document availability on a historical issue date.

The [product study, sections 2.1 and 3.1](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2026GL126031) describes 15 ascending frames on five tracks, a January 2015 time reference and GNSS control in ITRF. The metadata's single ascending LOS refers to the projection assumption. It does not count tracks in the mosaic. We retain native signs and interpret downward movement as negative. Horizontal motion may affect this vertical estimate.

## Marand

Elliott, J.R., Fang, J., Lazecky, M., Maghsoudi, Y., Ou, Q., Payne, J., Rollins, J.C., Wang, D., Hooper, A., and Wright, T. (2026). [Deformation, Strains and Velocities for the Alpine Himalayan Belt from trans-continental Sentinel-1 InSAR and GNSS](https://catalogue.ceda.ac.uk/uuid/5c8a8297aed24118b23440f6742b860e/). NERC EDS Centre for Environmental Data Analysis. Cited 27 December 2026. [Associated article](https://doi.org/10.1016/j.rse.2026.115320).

The [version 1.0 release notes](https://dap.ceda.ac.uk/neodc/comet/publications_data/AHB_LiCSBAS/v1.0/00README_catalogue_and_licence.txt) and catalog specify [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Contains public sector information licensed under the Open Government Licence v3.0. The study used the December 2025 export of [frame 079D_05210_131313](https://data.ceda.ac.uk/neodc/comet/publications_data/AHB_LiCSBAS/v1.0/AHB_LiCSBAS_outputs.202512_unzipped/079D_05210_131313/). Its cumulative HDF5 file was 282,575,385 bytes, MD5 `9b64c3e2656a601750dd13b3bd15c721`. Line-of-sight increments were calculated on an approved core using acquisition dates and gap checks. We follow the [LiCSBAS frame convention](https://github.com/comet-licsar/LiCSBAS/blob/master/bin/LiCSBAS13_sb_inv.py) of mm and positive shortening. This is a processing assumption. An independent sign check for this exact export is unavailable. No sign reversal or vertical conversion was applied. Do not transfer the sign of a regional GNSS velocity mosaic to this time series. The [CEDA catalog](https://catalogue.ceda.ac.uk/uuid/5c8a8297aed24118b23440f6742b860e/) lists 22 May 2026 as the publication date.

The recorded reference rectangle is `228:229/155:156` in column/row order. It lies outside the study core. Motion at the processing reference can remain in frame-relative increments. We did not extract that site's time series.

## Spatial interpretation

The NCP core covers 114.30–115.50°E and 36.35–37.55°N on a 139 × 139 grid. The Marand core covers 45.25–46.25°E and 37.95–38.95°N on a 100 × 100 grid. A full 25-pixel block spans approximately 19.17 × 23.98 km and 21.77 × 27.80 km respectively, east–west then north–south. These are grid dimensions estimated at the middle latitude using a 6371.0088 km radius. Equal weighting of eligible sites does not establish representativeness for a whole administrative or geological region.

## Adaptations

Both sources were spatially restricted, temporally resampled, differenced, transformed for the registered controls and summarized by origin. All tables and figures present derived research calculations. The original historical processing chains cannot be reconstructed as they would have appeared in real time. No data provider endorses the interpretations here.
