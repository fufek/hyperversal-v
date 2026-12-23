# NOIRLab archive adapter

Uses the official NSF NOIRLab Astro Data Archive through the supported astroquery.noirlab client.

- Archive: https://astroarchive.noirlab.edu
- Documentation: https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html

Install the optional client:

    python -m pip install -e ".[noirlab]"

Search public archive metadata:

    hv5-archive-noirlab --field object --contains M31 --limit 100

The adapter records the query and returned file metadata. It does not download observation files, access proprietary data, or interpret/calibrate FITS science data. Archive field names and available columns depend on the service; use the documented metadata field discovery when adapting searches.
