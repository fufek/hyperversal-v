# Quad9 DNS probe for the British Library IIIF manifest

This isolated GitHub Actions workflow temporarily configures the ephemeral
Ubuntu runner to use Quad9's no-threat-blocking resolver addresses
`9.9.9.10` and `149.112.112.10`.

It then:
1. resolves `bl.digirati.io` through the runner's configured resolver;
2. downloads the British Library IIIF Presentation manifest over HTTPS;
3. validates that the response is a UTF-8 JSON object;
4. uploads the raw manifest as a short-lived Actions artifact.

The workflow does not change repository-wide CI, user-device DNS, or any
persistent infrastructure. It does not disable TLS or use an unverified
mirror. If DNS resolution succeeds but the HTTPS request fails, the logs
separate those two failure stages.

A successful JSON parse is not yet proof that the manifest has valid IIIF
canvas structure or that a canvas is folio 2 verso. Those checks follow after
retrieval. The artifact is retained for 14 days.
