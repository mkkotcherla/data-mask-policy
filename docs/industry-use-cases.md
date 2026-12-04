# Industry policy examples

All inputs are synthetic. The [shared example file](../examples/industry.json) contains each input, policy, context, and expected result. Use the same code with any example ID.

## Run the examples

Use the commands under each industry from the repository root. The examples load the policy, synthetic input, and optional trusted context from `examples/industry.json` and print the sanitized JSON.

For Node.js, run `npm ci` and `npm run build` once before running an example. For Python, the commands use the local package source through `PYTHONPATH=python`.

You can also adapt the same policy loader in an application. The snippets below use the banking fixture.

```js
import { readFileSync } from 'node:fs';
import { createMasker } from 'data-mask-policy';
const cases = JSON.parse(readFileSync('examples/industry.json', 'utf8'));
const example = cases.find(item => item.name === 'banking');
const masker = createMasker(example.policy);
console.log(masker.apply(example.data, example.context ? { context: example.context } : {}));
// { transactionRef: 'TX-DEMO-1', cardNumber: '***1234' }
```

```python
import json
from pathlib import Path
from data_mask_policy import create_masker

cases = json.loads(Path('examples/industry.json').read_text())
example = next(item for item in cases if item['name'] == 'banking')
masker = create_masker(example['policy'])
print(masker.apply(example['data'], context=example.get('context')))
# {'transactionRef': 'TX-DEMO-1', 'cardNumber': '***1234'}
```

## Banking and financial services · `banking`

Send a transaction receipt to customer support. Protect `cardNumber` with `card`, and permit `transactionRef` for the stated workflow.

```sh
node examples/run-industry.mjs banking
PYTHONPATH=python python examples/run_industry.py banking
```

Expected output is `{"transactionRef": "TX-DEMO-1", "cardNumber": "***1234"}`. Only an approved receipt may show last four digits. Use full redaction for shared logs. The synthetic card string tests display transformation without payment validation.

## Insurance · `insurance`

Route a claim summary to an external review queue. Protect `beneficiaryName` with `redact`, and permit `claimRef` for the stated workflow.

```sh
node examples/run-industry.mjs insurance
PYTHONPATH=python python examples/run_industry.py insurance
```

Expected output is `{"claimRef": "CL-DEMO-1", "beneficiaryName": "[REDACTED]"}`. Review claim notes separately before sharing them with external reviewers. The claim reference can still identify a person through other systems.

## Healthcare · `healthcare`

Send appointment status to a reporting service. Protect `patientId` with `redact`, and permit `appointmentStatus` for the stated workflow.

```sh
node examples/run-industry.mjs healthcare
PYTHONPATH=python python examples/run_industry.py healthcare
```

Expected output is `{"appointmentStatus": "checked-in", "patientId": "[REDACTED]"}`. Keep clinical notes, contact fields and patient lookup links outside the export schema. Times and appointment metadata can still identify patients in small cohorts.

## E-commerce · `ecommerce`

Expose an order status summary to support. Protect `email` with `email`, and permit `orderId` for the stated workflow.

```sh
node examples/run-industry.mjs ecommerce
PYTHONPATH=python python examples/run_industry.py ecommerce
```

Expected output is `{"orderId": "ORDER-DEMO", "email": "d***@example.test"}`. Treat the remaining domain as sensitive when it identifies an employer or organization. Email masking assumes the input is a structured email field.

## Retail · `retail`

Show a loyalty activity reference on a kiosk. Use `path: "loyaltyId"` to select the field and `strategy: "identifier"` to mask it. The default output keeps the last four code points. Use `options.visibleSuffix` to change that count and `options.maskChar` to change the mask character. The strict allowlist keeps `activity` and the masked `loyaltyId`.

```sh
node examples/run-industry.mjs retail
PYTHONPATH=python python examples/run_industry.py retail
```

Expected output is `{"activity": "points-earned", "loyaltyId": "***0123"}`. Use the kiosk policy only after checking who may view the activity. A suffix can link activity across receipts.

## Human resources · `hr`

Expose job family records to staff outside authorized HR. Protect `salary` with `redact`, and permit `jobFamily` for the stated workflow.

```sh
node examples/run-industry.mjs hr
PYTHONPATH=python python examples/run_industry.py hr
```

Expected output is `{"jobFamily": "engineering", "salary": "[REDACTED]"}`. Derive the role from an authenticated identity. Missing role fails the request. Salary redaction changes the field type, so use a matching output schema.

## Recruitment · `recruitment`

Share pipeline stage with a hiring panel. Protect `candidatePhone` with `remove`, and permit `stage` for the stated workflow.

```sh
node examples/run-industry.mjs recruitment
PYTHONPATH=python python examples/run_industry.py recruitment
```

Expected output is `{"stage": "screen"}`. Keep phone access in the recruitment system. Free-text interview notes require a separate review.

## Education · `education`

Send an enrollment status feed to a program coordinator. Protect `studentId` with `identifier`, and permit `enrollmentStatus` for the stated workflow.

```sh
node examples/run-industry.mjs education
PYTHONPATH=python python examples/run_industry.py education
```

Expected output is `{"enrollmentStatus": "active", "studentId": "***0123"}`. Check who can join the reference back to the student directory. The suffix is subject to collisions and must never serve as a primary key.

## Travel · `travel`

Review booking support cases with reduced document exposure. Protect `passport` with `passport`, and permit `bookingRef` for the stated workflow.

```sh
node examples/run-industry.mjs travel
PYTHONPATH=python python examples/run_industry.py travel
```

Expected output is `{"bookingRef": "BOOK-DEMO", "passport": "***001"}`. Use selective display only in the approved support channel. The preset performs no passport format or nationality verification.

## Hospitality · `hospitality`

Send housekeeping room status without guest contact fields. Protect `guestEmail` with `remove`, and permit `roomStatus` for the stated workflow.

```sh
node examples/run-industry.mjs hospitality
PYTHONPATH=python python examples/run_industry.py hospitality
```

Expected output is `{"roomStatus": "ready"}`. Exclude reservation notes from the integration schema. Operational metadata may still reveal occupancy.

## Government · `government`

Share application stage with a restricted service desk. Protect `citizenId` with `redact`, and permit `status` for the stated workflow.

```sh
node examples/run-industry.mjs government
PYTHONPATH=python python examples/run_industry.py government
```

Expected output is `{"status": "in-review", "citizenId": "[REDACTED]"}`. Keep source identifiers in the records service. Review user-entered notes independently. Case attributes may permit linkage when combined with outside records.

## Telecommunications · `telecommunications`

Provide line activation status to support. Protect `subscriberRef` with `identifier`, and permit `activation` for the stated workflow.

```sh
node examples/run-industry.mjs telecommunications
PYTHONPATH=python python examples/run_industry.py telecommunications
```

Expected output is `{"activation": "pending", "subscriberRef": "***0123"}`. Retain partial references only where they aid approved support workflows. Masked references are unsuitable for subscriber authentication.

## Manufacturing · `manufacturing`

Send a production status update to an outside vendor. Protect `contractPrice` with `replace`, and permit `lineStatus` for the stated workflow.

```sh
node examples/run-industry.mjs manufacturing
PYTHONPATH=python python examples/run_industry.py manufacturing
```

Expected output is `{"lineStatus": "scheduled", "contractPrice": "withheld"}`. Apply the policy before serialization to keep original price out of request logs. Consumers must accept the replacement string in lieu of a number.

## Logistics · `logistics`

Send delivery status to a warehouse display. Protect `deliveryAddress` with `remove`, and permit `shipmentStatus` for the stated workflow.

```sh
node examples/run-industry.mjs logistics
PYTHONPATH=python python examples/run_industry.py logistics
```

Expected output is `{"shipmentStatus": "in-transit"}`. Restrict full delivery addresses to the routing system. A status record can still be sensitive when joined to an external tracking feed.

## Legal services · `legal`

Exchange a matter status feed with the billing team. Protect `clientName` with `redact`, and permit `matterStatus` for the stated workflow.

```sh
node examples/run-industry.mjs legal
PYTHONPATH=python python examples/run_industry.py legal
```

Expected output is `{"matterStatus": "opened", "clientName": "[REDACTED]"}`. Exclude privileged descriptions and attachments from this schema. The source matter and its retention controls remain the responsibility of the application.

## Real estate · `real-estate`

Export listing workflow status to a reporting process. Protect `ownerContact` with `remove`, and permit `listingStatus` for the stated workflow.

```sh
node examples/run-industry.mjs real-estate
PYTHONPATH=python python examples/run_industry.py real-estate
```

Expected output is `{"listingStatus": "draft"}`. Restrict owner contact to authorized title and sales operations. Address and parcel data have separate exposure risks.

## SaaS · `saas`

Return a tenant diagnostic summary to customer support. Protect `token` with `remove`, and permit `incident` for the stated workflow.

```sh
node examples/run-industry.mjs saas
PYTHONPATH=python python examples/run_industry.py saas
```

Expected output is `{"incident": "INC-DEMO"}`. Check tenant authorization before building the summary and remove all credentials. Tenant identity and internal topology may still be sensitive in other fields.

## Cybersecurity · `cybersecurity`

Write a structured authentication event to logs. Protect `authorization` with `redact`, and permit `event` for the stated workflow.

```sh
node examples/run-industry.mjs cybersecurity
PYTHONPATH=python python examples/run_industry.py cybersecurity
```

Expected output is `{"event": "authentication", "authorization": "[REDACTED]"}`. Mask before handing a record to the logging API. Keep exception bodies out of the fallback logger. This policy covers the configured structured event, including its documented shape.

## AI agents · `ai-agents`

Send an agent tool result into an LLM context. Protect `customerEmail` with `remove`, and permit `action` for the stated workflow.

```sh
node examples/run-industry.mjs ai-agents
PYTHONPATH=python python examples/run_industry.py ai-agents
```

Expected output is `{"action": "lookup-status"}`. Apply projection at both the tool boundary and the model request boundary. Unstructured model inputs require separate data review.

## Data analytics · `data-analytics`

Produce a restricted row for a synthetic analytics export. Protect `userIp` with `ip`, and permit `eventType` for the stated workflow.

```sh
node examples/run-industry.mjs data-analytics
PYTHONPATH=python python examples/run_industry.py data-analytics
```

Expected output is `{"eventType": "view", "userIp": "***"}`. Keep raw IP addresses out of downstream exports and notebook displays. Other event dimensions can support reidentification and require their own review.

The shared test suites verify each expected output and input immutability. Each fixture includes an unexpected field to verify that schema expansion stays outside the output. Add fixtures for missing required paths, trusted role variants where applicable, and any downstream schema constraints specific to your deployment.
