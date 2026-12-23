# MAST archive adapter

Uses the official STScI MAST API cone-search service.

- Endpoint: https://mast.stsci.edu/api/v0/invoke
- Service: Mast.Caom.Cone
- Documentation: https://mast.stsci.edu/api/v0/MastApiTutorial.html

Usage:

    hv5-archive-mast --ra 210.8023 --dec 54.349 --radius 0.24 --output mast-results.json

Coordinates are ICRS degrees; radius is degrees. The adapter returns observation metadata and preserves query parameters, retrieval time, and response SHA-256. It does not download data products or perform calibration. This first adapter is a cone search; advanced filtered searches and product downloads are separate future work.
