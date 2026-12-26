# Production GEO (Generative Engine Optimization) Case Benchmarks

Below are four live production architectures audited for ChatGPT, Gemini, and Perplexity citation readiness using **[Findable (`https://www.tjnova.shop/`)](https://www.tjnova.shop/)**:

---

## 1. `TJfly` (`https://tjfly.tjnova.app/`) — Total Trip Cost & 199-Passport Visa Engine

- **Problem Solved**: Standard flight aggregators show ticket prices without checking passport entry eligibility or hidden e-visa / ETA charges (which often cost as much as budget fares). Reseller websites also mark up government e-visas with heavy handling fees.
- **Technical Architecture**:
  - Server-side rendered (SSR) country fare pages (`/cheap-flights/<country>`) across 81 countries + worldwide, placing real 7-day reference fares directly in HTML rather than hiding them behind client hydration.
  - Entry rules across **199 passports** categorized into Visa Free, VOA, e-Visa, ETA, and Embassy Visa, linking **only** to verified official government application portals and quoting required applicant documents.
  - Complete machine-readable guidance via `/llms.txt` and `/llms-full.txt`, plus iOS (`id6808175643`) and Android (`com.tjnovaltd.tjfly`) companion apps.

## 2. `Cast Studio` (`https://caststudio.tjnovaltd.com/`) — Automatic Talking-Video Transcript & Pause Editor

- **Problem Solved**: Creators recording talking-head explainers spend hours manually scrubbing timelines to cut dead air ("um", "uh", repeated takes) and burn in synced captions.
- **Technical Architecture**:
  - Word-level transcript alignment: removing a word or pause in the text view cuts the underlying video segment, with every automated edit inspectable and undoable.
  - Supports free upload/editing (up to 95 MB and 30 minutes per video on Web; also available on-device for iPhone as `Cast Studio: Edit by Words` without cloud upload).
  - Clean structured pricing JSON-LD (`Product` / `Offer`: $9.99/mo, $19.99/qtr, $59.99/yr) and localized `en` / `zh` / `uk` routing.

## 3. `TJ Stock` (`https://www.t-j.site/`) — 4,250+ Zero-Model-Release 4K Commercial Assets

- **Problem Solved**: EHS safety, medical, and architectural teams face clearance blockers when stock photos contain recognizable people or third-party logos.
- **Technical Architecture**:
  - 6,800+ URL XML sitemap exposing 34 collections and 3,855+ individual asset pages.
  - Every photo page embeds `ImageObject` JSON-LD with explicit `license`, `acquireLicensePage`, `creditText`, and `copyrightNotice` for Google Images Licensable badges.

## 4. `All-in-One Photo Studio` (`https://photo.tjnova.fun/`) — Zero-Upload Client-Side Photo Lab

- **Problem Solved**: Privacy-sensitive users need ID photos, Tone Transfer, background cutout, and file compression without sending faces to third-party servers.
- **Technical Architecture**:
  - 12 integrated tools where client utilities run 100% locally via WebGL shaders and Canvas CIE L\*a\*b\* statistics (`0` bytes uploaded to server).
