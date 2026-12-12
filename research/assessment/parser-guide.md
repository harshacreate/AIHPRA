# Reviewer instructions for response fixtures

Use only your assigned packet. Label the designated property on the supplied response and give a short reason citing the relevant field or markup. Use present for an observed positive property, missing for a determinate negative observation, and unknown for insufficient or inapplicable evidence. An HTTP error response leaves the intended document unassessed. The capture-complete flag tells you whether an unseen suffix could change the answer. Work independently before seeing candidate claims, AIHPRA output or the other sheet.

| Control | Property to judge |
|---|---|
| tls | The response was supplied over HTTPS. The fixture records transport; it cannot establish the validity of a real certificate. |
| hsts | On HTTPS, the first HSTS field declares one valid max-age of at least 31,536,000 seconds. |
| csp | An HTML document has a nonempty enforcing Content-Security-Policy field. Report-only policies do not enforce. |
| framing | The HTML response declares a recognized restriction through an enforcing frame-ancestors directive or applicable X-Frame-Options. Explain ambiguous or conflicting fields. |
| nosniff | An X-Content-Type-Options field contains the nosniff token as its field value. |
| referrer | The effective recognized policy is no-referrer, same-origin, strict-origin or strict-origin-when-cross-origin. Check the last recognized token. |
| cookies | Every cookie issued in this response has the Secure attribute. No cookies issued gives unknown. |
| mixed | The inspected HTTPS HTML document contains no recognized HTTP resource references. One such reference establishes missing. A clean prefix alone cannot establish present. |
| integrity | The document has third-party script/stylesheet references and all have recognizable integrity metadata. One observed unpinned external reference establishes missing. No qualifying asset or an inconclusive prefix gives unknown. |

Record ambiguity in your rationale. Return only the coded sheet to the coordinator through the agreed channel. Do not enter real hosts, credentials or personal details in the response.
