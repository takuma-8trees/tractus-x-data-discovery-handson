# Attribution and scope

This local lab integrates Eclipse Tractus-X software. It is not a certified or production dataspace.

- Umbrella source, Bruno API examples, Helm profile and PartAsPlanned sample structure: [Eclipse Tractus-X Umbrella, commit 4a742d58e53e6d0b9218c8a08fb3e2b85a5719a0](https://github.com/eclipse-tractusx/tractus-x-umbrella/tree/4a742d58e53e6d0b9218c8a08fb3e2b85a5719a0). Copyright Contributors to the Eclipse Foundation and the contributors named in each source file. Code is Apache-2.0; documentation is CC-BY-4.0. The sample identifiers and values have been changed for this lab.
- DTR, Discovery Finder, BPN Discovery, IdentityHub, Issuer and BDRS retain their upstream notices. The ARM repackaging copies `/legal` or the entire `/app` directory, including LICENSE, NOTICE and dependency notices. It changes the JRE packaging, not the application JAR.
- `deploy/umbrella-lint-fix.patch` modifies the pinned Umbrella template. Its original copyright and SPDX headers remain in the source. The patch fixes whitespace, waits for the issuer schema, and removes shell tracing of credentials.
- Each dependent container and Helm chart retains its own license. The use of the Umbrella chart does not make every dependency Apache-2.0. In particular, inspect the license of the pinned HashiCorp Vault distribution before redistribution.

No container images, generated credentials or upstream repositories are published by this workspace.
