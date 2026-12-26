# HYPERVERSAL Voyager Linux Edition

Debian-based container prototype for ground research, not a standalone distribution or spacecraft software. No RF, DSN, uplink or flight-control capability.

From repository root:
```sh
docker build -f deploy/voyager-linux/Dockerfile -t hyperversal-voyager .
docker run --rm --network none hyperversal-voyager
```

The default command runs repository unit tests without network. This image has not been built or tested. Base image tag is not pinned to a digest. A future release needs reproducible package versions, verified build, SBOM, and isolated integration tests before publication. A bootable ISO would require a separate installer and hardware validation.
