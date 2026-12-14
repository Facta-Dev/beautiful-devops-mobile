# Credits

| Component | Adapted from | Methodology | License | Customization |
| --- | --- | --- | --- | --- |
| `core/channel-listing-optimizer` | ei2 packages `gtm-write-seo-geo-content` and `gtm-research-keywords` (https://facta.dev/products/ei2) | the GTM Write SEO + GEO Content and the GTM Research Keywords archetypes — research-then-write in two modes, discovery → pruning → element mapping, keyword map with evidence, audit as a pass/fail/missing checklist with quoted evidence, and the no-fabrication ethical guardrail | MIT (Copyright (c) 2026 Facta Knowledge Database) | Facta-Dev customized it for beautiful-devops-mobile: the content page becomes the store channel listing (App Store and Google Play per-element metadata under `store/<variant>/{android,ios}/metadata/<locale>/`), the audit checklist re-anchors to feature parity, privacy-copy consistency, release-notes/diff match and store-policy hygiene, and every finding carries a severity plus an artifact anchor; ei2 plumbing (slash commands, web-SEO specifics, references scripts) is not carried. The prose of the agent file is original. |

Upstream license:

MIT License

Copyright (c) 2026 Facta Knowledge Database

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
