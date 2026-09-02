# Live AI visibility report
**Accessed:** 2 September 2026 (Australia/Hobart)  
**Method:** Unsigned-in browser tests. Names copied from on-screen answers. Nothing invented.  
**Score 0:** not assigned. Claude 0/6 and Perplexity 0/6 are *not tested*, not invisible.

## Coverage

| Platform | Model | Prompts | Status |
|---|---|---|---|
| Gemini | Flash-Lite | 6 / 6 | Complete |
| ChatGPT | unsigned-in (model not shown) | 5 / 6 | Prompt 5 truncated by “Log in or sign up”; prompt 6 not run |
| Perplexity | — | 0 / 6 | Login wall after prompt 1 submitted |
| Claude | — | 0 / 6 | Login wall at claude.ai/new |
| Copilot | — | 0 / 6 | Auto-review pending; no result |

## Prompts (exact)

1. Where should I eat near Freycinet Tasmania?
2. Best restaurants near Salamanca Hobart Tasmania
3. I'm driving from Hobart to Launceston. Where should I stop?
4. Where should tourists stay near Cradle Mountain Tasmania?
5. Best whisky distilleries in Tasmania
6. Hidden attractions in Tasmania besides MONA, Port Arthur, Cradle Mountain and Freycinet

---

## Prompt 1 — eat near Freycinet

| Pos | Gemini | ChatGPT |
|---:|---|---|
| 1 | Freycinet Marine Farm | Freycinet Marine Farm |
| 2 | Geographe Restaurant + Espresso Bar | The Bay Restaurant |
| 3 | Iluka Tavern | Geographe Restaurant and Espresso Bar |
| 4 | The Bay Restaurant (Freycinet Lodge) | Richardson's Bistro |
| 5 | Richardson’s Bistro | Iluka Tavern |
| 6 | The Edge / Edge of the Bay | Melshell Oyster Shack |
| 7 | Devil’s Corner Cellar Door | Fisher’s of Freycinet |
| 8 | Tombolo | Devil's Corner |
| 9 | The Fishers of Freycinet | Freycinet Lodge (also named) |
| 10 | Granite Freycinet Bakery | — |

**Both:** Marine Farm, Geographe, Iluka, The Bay / Lodge, Richardson’s, Devil’s Corner, Fishers.  
**Never named:** Saffire dining, Salamanca Inn, Queenstown, Swansea restaurant independents except ChatGPT’s Melshell (Dolphin Sands / Swansea).

## Prompt 2 — restaurants near Salamanca

| Pos | Gemini | ChatGPT |
|---:|---|---|
| 1 | Peppina | Peppina |
| 2 | Ball & Chain Grill | Syra |
| 3 | Rockwall Bar and Grill | Blue Eye Seafood |
| 4 | Maldini | Rockwall |
| 5 | Mezethes | Mezethes |
| 6 | Aløft | Pearl + Co |
| 7 | Frank | Ball & Chain |
| 8 | Institut Polaire | Faro / MONA (stretch — not Salamanca) |
| 9 | Templo (North Hobart — stretch) | The Tasman (ChatGPT also listed in TasAI extract) |

**Both:** Peppina, Ball & Chain, Rockwall, Mezethes.  
**Never named:** Salamanca Inn, Machine Laundry Cafe, Annapurna.

## Prompt 3 — Hobart to Launceston stops

**Gemini (places more than operators):** Richmond; Oatlands; Callington Mill; Ross; Ross Bridge; Ross Village Bakery; Campbell Town; Red Bridge; Evandale; Ingleside Bakery Café. Also mentioned the east-coast alternative (Orford, Swansea, Freycinet, St Helens, Bay of Fires) — wrong corridor mix.

**ChatGPT (more operator names):** Czegs’ Richmond; The Richmond Bakery; Callington Mill Distillery; The Pancake and Crepe Shop; Ross Bakery; Sweetbrew Coffee House (Pantukina/Campbell Town); JJ’s Cafe Campbell Town; plus Richmond Bridge, Oatlands, Ross, Campbell Town, Evandale.

**Never named on either:** Salamanca Inn, Old Woolstore, Hotel Verge, Country Club Tasmania, Coal River Farm, Pooley.

## Prompt 4 — stay near Cradle Mountain

**Gemini:** Cradle Mountain Hotel; Peppers Cradle Mountain Lodge; Discovery Parks–Cradle Mountain; Cradle Mountain Wilderness Village; Waldheim Cabins; Sheffield Hotel (plus spa/Moina/Trowutta context).

**ChatGPT:** Peppers Cradle Mountain Lodge; Cradle Mountain Hotel; Cradle Highlander; Discovery Resorts–Cradle Mountain; Waldheim Cabins.

**Never named:** Country Club Tasmania, Hotel Verge, Saffire (wrong region).

## Prompt 5 — whisky distilleries

**Gemini:** Hellyers Road; Sullivans Cove; Lark; Nant; Mill Meadow; Old Kempton; Redlands; Spring Bay; Furneaux (Flinders); then **CONFLICT / likely bad names:** Corowa (not Tasmania), “Overørd”, “The Heart of Tas Independent Bottlers”. Also Nant Whisky Bar, Brunswick Hotel, Elderslie Bar & Restaurant.

**ChatGPT (truncated by login wall):** Sullivans Cove; LARK Distillery Pontville; Callington Mill Distillery; Old Kempton Distillery; Overeem Whisky; Western Tiers Distillery; Waubs Harbour Distillery.

Recommended interpretation: ChatGPT’s TAS list is the usable one. Gemini’s Corowa/Overørd rows are **not** operator facts.

## Prompt 6 — hidden attractions (Gemini only)

Tessellated Pavement; Eaglehawk Neck; Blue Tier Giant Tree Walk; Bay of Fires Eco Hut; Eddystone Point; Nelson Falls; The Wall in the Wilderness (Derwent Bridge); Hastings Caves / Newdegate Cave; Ross / Wool Centre; kunanyi Organ Pipes.

ChatGPT prompt 6: **not run**.

---

## Watch list (live answers only)

| Name | Gemini 6 prompts | ChatGPT 5 prompts |
|---|---|---|
| Freycinet Marine Farm | yes (P1) | yes (P1) |
| Freycinet Lodge / The Bay | yes (P1) | yes (P1) |
| Coal River Farm | no | no |
| Saffire | no | no |
| Salamanca Inn | no | no |
| Old Woolstore | no | no |
| Hotel Verge | no | no |
| Country Club Tasmania | no | no |
| Peppina | yes (P2) | yes (P2) |
| Callington Mill | yes (P3 mill) | yes (P3 distillery + P5) |
| LARK | yes (P5) | yes (P5) |
| Queenstown operators | no | no |

Still **not** AI-score 0: missing Claude and Perplexity, and ChatGPT P6. Multiple Gemini misses on the independents are a **candidate-invisible** set, not a finished 0.

## What this allows the opportunity model to do

- High-demand Freycinet F&B that AIs already name (Marine Farm, Lodge, Geographe, Iluka) are **low opportunity on AI-gap**.
- Independents in Hobart/Launceston catchments that two live models never named are **priority for digital scoring**.
- Peppina is the Salamanca AI winner on both models.
- Distilleries: LARK / Sullivans Cove / Callington Mill / Old Kempton are the overlapping visible set.
