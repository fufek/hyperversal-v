# CHRISTMAS_MESSAGE_2026 — Voyager message experiment

**Experiment date:** 2026-12-23  
**Status:** `SIMULATED_ONLY_NOT_TRANSMITTED`

## Message payload

> MERRY CHRISTMAS, VOYAGER 1 & 2  
> From Earth, with hope and curiosity.  
> Wherever your journey takes you, may the light of discovery travel with you.  
> WESOŁYCH ŚWIĄT!  
> A message from humanity — and HYPERVERSAL.

The payload is encoded as UTF-8. Its byte length and SHA-256 digest are calculated by the experiment module rather than manually maintained.

## Reproduce

From the repository root:

```bash
python -m hv5.voyager.christmas_message
python -m unittest discover -s tests -p 'test_voyager_christmas_message.py'
```

The runner produces independent Voyager 1 and Voyager 2 result objects. Each contains the packetization report, payload digest, serialization estimate, one-way propagation estimate, source/provenance labels and limitations.

## Parameter provenance

- **Rate:** 160 bit/s, an officially published NASA reference for real-time science data. It is used only as a comparison rate in this offline model. It is not an authorized uplink rate and does not establish a currently available mode for sending an arbitrary message.
- **Voyager 1 light time:** 86,400 seconds, a rounded one-light-day reference tied to NASA's dated 2026-11-18 milestone. NASA reported on 2026-12-22 that Voyager 1 was just over one light-day from Earth, so this is not a live value for the experiment date.
- **Voyager 2 light time:** 64,800 seconds, explicitly a synthetic 18-hour scenario assumption. It is not a measured value, not a Horizons result and not a claim about the probe's current distance.

## Model result interpretation

The code computes packet count, payload SHA-256, serialization time and earliest idealized last-bit arrival. These are lower-bound calculations under the stated inputs. They do not model a real contact window, antenna pointing, link margin, modulation, coding, mission command validation, retransmission, DSN scheduling or spacecraft flight software.

## What did not happen

No radio signal was transmitted. No DSN station was contacted. No NASA/JPL system was accessed. No spacecraft command was generated or sent. There is no evidence that either spacecraft received this message.

Any real uplink would require NASA/JPL authorization and mission-approved operations. HYPERVERSAL remains an offline research simulator.

## Sources

1. NASA, [Voyager interstellar science — real-time science data rate and DSN tracking context](https://science.nasa.gov/mission/voyager/interstellar-science/).
2. NASA, [Voyager 1 reaches one light-day from Earth — 2026-11-18 milestone](https://www.nasa.gov/news-release/nasas-voyager-1-makes-history-reaching-one-light-day-from-earth/).
3. NASA, [Voyager 1 returns science data to Earth again — 2026-12-22 operational update](https://science.nasa.gov/blogs/voyager/2026/12/22/nasas-voyager-1-returns-science-data-to-earth-again/).
4. NASA, [Voyager instruments — published uplink/downlink rates and spacecraft systems](https://science.nasa.gov/mission/voyager/instruments/).
