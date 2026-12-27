# Data sources and attribution

The research used two fixed releases. Obtain data and terms directly from the providers. No raw InSAR archives, individual displacement histories, per-site identifiers, per-site coordinate arrays, training packages or model weights are included. The metadata contains the source grids and the registered rectangles needed to enforce spatial boundaries.

## North China Plain

Zhou Wu (2026). [InSAR deformation time series in the North China Plain during 2015–2025](https://doi.org/10.6084/m9.figshare.33170795.v1). Figshare, version 1. The [DataCite record](https://api.datacite.org/dois/10.6084/m9.figshare.33170795.v1) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [Figshare API record](https://api.figshare.com/v2/articles/33170795/versions/1) has an empty license field. Verify the version and terms before redistribution. See the [associated GRL study](https://doi.org/10.1029/2026GL126031) and [processing method](https://doi.org/10.1016/j.rse.2025.115226).

The source file was `InSAR_Deformation.zip` (271,938,251 bytes, provider MD5 `b3f955e0658d0b0ed9f094388ef1b009`). Monthly vertical estimates were assigned to month ends, cropped to the registered research core and converted to 90-day increments for a historical analysis. Month ends are a modeling convention.

## Marand

Elliott, J.R., Fang, J., Lazecky, M., Maghsoudi, Y., Ou, Q., Payne, J., Rollins, J.C., Wang, D., Hooper, A., and Wright, T. (2026). [Deformation, Strains and Velocities for the Alpine Himalayan Belt from trans-continental Sentinel-1 InSAR and GNSS](https://catalogue.ceda.ac.uk/uuid/5c8a8297aed24118b23440f6742b860e/). NERC EDS Centre for Environmental Data Analysis. Cited 27 December 2026. [Associated article](https://doi.org/10.1016/j.rse.2026.115320).

The [version 1.0 release notes](https://dap.ceda.ac.uk/neodc/comet/publications_data/AHB_LiCSBAS/v1.0/00README_catalogue_and_licence.txt) and catalog specify [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Contains public sector information licensed under the Open Government Licence v3.0. The study used the December 2025 export of [frame 079D_05210_131313](https://data.ceda.ac.uk/neodc/comet/publications_data/AHB_LiCSBAS/v1.0/AHB_LiCSBAS_outputs.202512_unzipped/079D_05210_131313/). Its cumulative HDF5 file was 282,575,385 bytes, MD5 `9b64c3e2656a601750dd13b3bd15c721`. Line-of-sight increments were calculated on an approved core using acquisition dates and gap checks. Sign is positive toward the sensor.

## Adaptations

Both sources were spatially restricted, temporally resampled, differenced, transformed for the registered controls and summarized by origin. All tables and figures present derived research calculations. The original historical processing chains cannot be reconstructed as they would have appeared in real time. No data provider endorses the interpretations here.
