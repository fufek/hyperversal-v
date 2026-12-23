# HYPERVERSAL astronomy observatory registry

The initial registry catalogs major space- and ground-based facilities, the wavelength domains they observe, common product types, archive operators, and official archive entry points.

## Browse the registry

Install the project and run:

```bash
hv5-astro
hv5-astro --kind space
hv5-astro --kind ground --wavelength radio
hv5-astro "James Webb"
hv5-astro ALMA --json
```

The registry is a discovery/index layer. An archive URL is not evidence that an API adapter, authenticated download, or instrument-specific parser has already been implemented. Each facility carries an access status:

- `archive_api`: official archive portal with programmatic services; adapter still requires an implementation and tests.
- `ivoa_tap` / `tap`: archive supports Virtual Observatory table access; TAP client adapter is a planned shared integration.
- `vo_api`: Virtual Observatory protocols or archive APIs are documented; endpoint-specific adapter remains to be implemented.
- `provider_portal`: official provider portal; no generic machine-readable contract is asserted here.
- `data_release`: public data releases, not necessarily a continuously queryable archive.
- `planned`: archive/data service integration requires further verification and implementation.

## Initial archive integration priorities

1. **MAST** — Hubble, JWST, Roman, TESS, Kepler/K2 and Pan-STARRS holdings.
2. **HEASARC** — high-energy missions including Chandra, XMM-Newton, Fermi, Swift, NuSTAR and NICER.
3. **IRSA** — infrared missions and surveys including Spitzer, WISE, IRAS, Planck, Herschel and ZTF.
4. **ESO Science Archive** — VLT/VLTI, La Silla facilities, APEX and ESO products; programmatic access uses Virtual Observatory standards.
5. **NOIRLab Astro Data Archive** — Gemini, DECam and NOIRLab optical/infrared holdings.
6. **Radio archives** — ALMA, NRAO (VLA/VLBA), LOFAR and MeerKAT.

## Scientific integrity

- Preserve original files, checksums, archive identifiers, retrieval timestamps, data-release versions, citations, and license/access terms.
- Keep raw observations distinct from calibrated and science-ready products.
- Preserve FITS headers, WCS, units, coordinate frames, time systems, quality flags, and instrument configuration.
- Never combine observations merely because target names match: coordinate epoch, units, passband, instrument response, calibration level, and observation time matter.
- Respect proprietary periods, authentication, rate limits, embargoes, and archive acknowledgement requirements.
- A catalog entry does not imply live telescope control. HYPERVERSAL is an archive research client, not an observatory command system.

This registry is intentionally a curated starting point, not a claim to enumerate every telescope, instrument, survey, or historical archive worldwide.
