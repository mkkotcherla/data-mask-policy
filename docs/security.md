# Security and privacy

Use masking to limit which structured fields cross an application boundary and how much of each field is visible. Partial output, retained domains and stable suffixes may still be personal data and may support linkage. Full redaction replaces content with a constant. Removal and projection reduce the data a destination receives. Review error handling and access policy alongside field-level tests.

| Control | Purpose |
| --- | --- |
| Masking | Obscure some or all characters in a view |
| Redaction and field removal | Replace or remove selected content before disclosure |
| Data minimization | Limit the attributes and amount of personal data used for a purpose |
| Pseudonymization | Reduce direct association with an individual while managing additional identifying information |
| Tokenization | Substitute a token mapped to source data by a controlled service |
| Encryption | Protect data cryptographically with keys |
| Anonymization | Reduce identifiability under the applicable standard and threat model |
| Access control | Enforce which subjects may take which actions on data |
| Data loss prevention | Identify and control sensitive transfer across organizational boundaries |

A reviewed mask policy can be one implementation control for an authorized output, with separate processes for enforcement, retention and review. Requirements vary by use case and applicable regime.

- GDPR, the India DPDP Act and California's CCPA as amended by the CPRA provide relevant data minimization or handling context. Review the obligations against the actual processing purpose and retained identifiers. [EUR-Lex GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj) · [India Code DPDP Act](https://www.indiacode.nic.in/indiacode/handle/123456789/22037?view_type=browse) · [CalPrivacy](https://cppa.ca.gov/regulations/)
- For health data, HHS describes HIPAA de-identification methods and verification obligations. Record masking alone leaves other identifiers and linkage risks. [HHS guidance](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html)
- For payment data, choose the representation required for an approved display and review handling and storage separately. [PCI Security Standards Council](https://www.pcisecuritystandards.org/standards/pci-dss/)
- SOC 2 and ISO/IEC 27001 concern wider controls and their evidence. Versioned policy changes and synthetic regression evidence can support an organization's own review of a data exposure control. [AICPA SOC services](https://www.aicpa-cima.com/resources/landing/system-and-organization-controls-soc-suite-of-services) · [ISO/IEC 27001](https://www.iso.org/standard/27001)

Prefer full redaction or removal for secrets and credentials. Use partial payment or personal identifiers only for a purpose that requires the visible portion. For AI, process structured arguments, records and metadata before inserting them into a prompt. Review free text and its disclosures upstream.

See [SECURITY.md](../SECURITY.md) for private reporting and the [threat model](security/threat-model.md) for tested assumptions and residual exposure.
