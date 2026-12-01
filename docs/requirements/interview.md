# Karti Frame (`sage`) · ideation interview

Run with the `karti-ideation` skill. Answers are Ty's, recorded as given (lightly cleaned for spelling).
Open questions and proposed defaults are marked **Open**.

## Round 1 · Problem and people · 2026-11-30

**What problem does it solve, and for whom?**
> The kitchen magnet has for far too long been static! We must embrace the ability to add sentimental images,
> task lists, affirmations, etc. on the fridge without taking up a ton of space.

**Who is the user / buyer, and what do they use today?**
> People who want to spice up their fridge art game, or the type-B-style doers that just want to remember what
> is priority today, to someone who just wants to be reminded that they are special.

**What makes someone love it / return it?**
> First impressions come from two feats: unboxing and installation. We must nail those aspects if we want to
> ensure that someone loves the product. Customers tend to get frustrated when something isn't easily
> completed, especially for products like this.

**What must it do perfectly, and what can be "okay"?**
> The usability, image quality and rendering must be better than what is on the market. Battery life can be
> just okay, i.e. 6-month battery life vs. 1 year.

**Panel?**
> Around the 4.7" ET047TC1. I have begun the design with those as the prototype displays. Start with the
> monochrome display (Karti Frame mono), then work on designing a color frame after.

**Takeaways**
- Three use modes: sentimental images, task lists / priorities, affirmations.
- Make-or-break moments: unboxing and installation (zero-frustration setup).
- Image quality and rendering are the differentiator; battery life target ≥ 6 months.
- Product line: **Karti Frame mono** first, color variant later.
- **Open:** confirm the exact panel part number and resolution/grayscale depth (ET047TC1 vs E Ink ED047TC1, 960×540, 16 gray levels).

## Round 2 · Where it lives · 2026-11-30

**Where will it be?**
> Virtually anywhere a magnet can land, from tool boxes to fridges. It should also have a mechanical stand that
> holds it up without a magnet. The stand shouldn't interfere with magnet strength.

**Temperature and humidity?**
> Standard room temperature swings. The max it can face is 0–100 degrees if placed in a garage. It can face 90%
> humidity; more than likely it will face 50–80%.

**Moisture and mess?**
> This device should not get wet. It should be rated for dust and water splashes/incidents, but waterproof it is not.

**Knocks and drops?**
> The biggest danger is the device falling, since e-paper displays are so fragile. Kids and pets add to this, and
> kids can break this device easily. Falls must be handled from at least 5–6' from the ground.

**Wi-Fi and lifetime?**
> Wi-Fi can be enabled, but configuration should be done primarily through a web server hosted on the device that
> it broadcasts. Life of at least 5 years, with a reach goal closer to 10.

**Takeaways → draft environment spec (confirm in the PRD)**
- Mounting: magnet on any steel surface **and** a built-in stand; the stand must not reduce magnet holding force.
- Operating temperature **0–100 °F (−18 to 38 °C)** (garage worst case). **Open:** confirm °F. Storage/shipping proposed −20 to 60 °C.
- Humidity up to 90 % RH, typical 50–80 %. **Open:** proposed "non-condensing", with conformal-coat decision at DVT for garage use.
- Ingress: dust and splashes, not waterproof → proposed target **IP54**.
- Drop: survive **1.8 m (6 ft) onto hard floor** (tile/concrete), multiple faces/corners: the critical requirement, given e-paper fragility.
- Connectivity: works standalone; setup through the device's own Wi-Fi access point + local web page; home Wi-Fi optional.
- Lifetime: ≥ 5 years (stretch 10): drives panel refresh budget, battery aging (replaceable?), and button/stand durability.

## Round 3 · What it does · 2026-11-30

**Must-haves, ranked**
> 1. Show a rotating set of photos on an interval set by the customer, where they're aware of expected battery
>    life vs. the interval they set.
> 2. Dead simple to install and use (user-guided setup and updates).
> 3. Calendar view: a custom or selected calendar design showing today's events, connected to a personal Gmail
>    calendar (nice, not required). Polls the calendar once a day; requires Wi-Fi.
> 4. Affirmations: a plus, not necessary. Would love a way for people to send notes to the device that show up
>    every morning (a note from dad to the kids, etc.).

**How does content get onto it?**
> Uploaded from a web server hosted on the device. Content is rendered for the screen before it's uploaded to the
> device, to save battery life.

**How often does it change?**
> User-togglable within respectable bounds and intervals we set in the UI. Default: every day.

**Buttons, switch, LEDs**
> Two buttons page through pictures and pin one for the day if you don't like the one selected. The same two
> buttons put the device into setup mode. The slide switch is a full power on/off, primarily for shipping. LEDs
> indicate charging status and low battery.

**Data and privacy**
> Keep everything fully local for the time being.

**Takeaways**
- v1 must: photo rotation with a user-set interval **and a live battery-life estimate in the UI**; guided setup and
  updates; daily calendar view.
- Rendering happens in the phone's browser on the device's web page (resize, crop, 16-level dither to the panel)
  so the device only stores and shows finished frames.
- Default refresh: daily. Allowed range set by us (proposal: 1 h – 7 days).
- Controls: 2 buttons (previous / next, pin for today; hold both = setup mode), slide switch = ship/power
  cut-off, LEDs = charging and low battery.
- Privacy: fully local; no Karti account or cloud in v1.
- **Open (conflict to resolve):** calendar and "notes from dad" need data from outside the home.
  Proposal: calendar via the user's **private iCal link** (the device polls it directly once a day; no Karti
  cloud, no Google login on the device). Remote notes need a relay service and are deferred to v2 unless Ty
  wants an opt-in cloud.
- **Open:** image storage. 960×540 at 4 bits ≈ 253 KB per frame, so 16 MB flash holds ~30–40 frames after
  firmware. Is that enough, or add microSD?

## Round 4 · Power, size, interaction · 2026-11-30

**Decisions from round 3's open questions**
> Defer "notes from dad" (relay service) to v2.
> Is it difficult to load the iCal from a phone? *(answered below)*
> Let's add the storage now, a slot or a soldered memory chip?

**Battery and charging**
> USB-C charge only. Thinking 1000–2000 mAh Li-ion.

**Size and feel**
> A minimalist-style picture frame, around 12.7 mm (½") thick.

**Magnet and stand**
> It must stay put when the fridge door slams. A kickstand may make the most sense, but another product already
> has a kickstand, so I'd love a differentiator in style. Minimal parts and sturdiness must hold true.

**Box and first five minutes**
> In the box: the device (with a frozen setup screen), a card with a QR code that leads to an instructional video,
> a USB-C cable, and a stand if required. First five minutes: turn the device on, it goes directly into setup mode,
> the user follows prompts on screen and on the phone, uploads pictures, and completes initial setup.

**Updates**
> Both, but primarily: connect to Wi-Fi and check for firmware updates hosted by Karti Labs.

**Takeaways**
- Remote notes: **v2** (needs a relay service).
- Calendar: private iCal link pasted during setup (one-time step; guided, see answer in conversation).
- Storage: add now. Recommendation: soldered serial NAND flash (e.g. 1 Gbit / 128 MB, ~500 frames) over microSD.
  No opening in the enclosure, no card to shake loose in a drop, easier IP54. **Open:** confirm.
- Battery: single-cell Li-ion pouch, 1000–2000 mAh, USB-C only.
- Thickness target: **12.7 mm** overall; minimalist frame look.
- Mount: magnets hold through a door slam; stand must be distinctive, minimal parts, sturdy, and must not
  weaken the magnets. **Open:** stand concept (options in conversation).
- Box: device showing its setup screen (e-paper holds it unpowered), QR card → video, USB-C cable, stand.
- First run: switch on → setup mode → guided on-screen + phone flow → upload photos → done.
- Updates: OTA from a Karti Labs-hosted update server (static files; no user data leaves the home) + manual
  upload on the device page as a fallback.

## Round 5 · Business and constraints · 2026-11-30

**Stand**
> Magnetic foot sounds cool.

**Price and cost**
> The cost is going to be more than expected, roughly $30–35 landed, so this should retail for roughly $50–60.

**Volume**
> EVT: 3 boards. First small batch from manufacturers: roughly 100. Year one: likely 1,000.

**Markets**
> Plan for all markets, but prioritize Canada and the US.

**Must-use / must-avoid**
> Prioritize parts we don't have to consign; that depends on the manufacturer we eventually go with.

**What EVT must show**
> The PCB is working, even if we have to jump out some wires. Fully rendered images with no banding. Power-off and
> dead batteries gracefully power off the device. The power path is stable. Mechanical fit-up is right.
> (May have missed something.)

**Takeaways**
- Stand: **magnetic foot** (one part; the frame's magnets hold it).
- Landed cost $30–35 vs retail $50–60 → **risk**: ~1.6–1.9× markup leaves little room for retail channels,
  returns and support. Options: COGS target ≤ $22–25, or retail $69–79, or DTC-only at launch. Decide at Concept.
- Volumes: EVT 3 · pilot 100 · year one 1,000.
- Certification plan: US (FCC) + Canada (ISED) first; design for CE/UKCA from the start.
- Sourcing: prefer parts the chosen assembler stocks (no consignment); keep alternates for both JLC and PCBWay.
- EVT exit criteria: see `docs/requirements/PRD.md` (expanded from Ty's list).

## Decisions after the interview · 2026-11-30
> We are going to start sales strictly direct only at launch. Pass gate. ET047TC1.
> Not sure which ones are EN/BOOT from the designators; they are the ones with the side tactile press.

- Channel: **direct-to-consumer only at launch.**
- Gate 00 Ideation: **passed.**
- Panel: **ET047TC1.**
- Switches (traced in the netlist): **S1 = EN (reset), S2 = IO0 (boot)**, both side-press TL3342. **SW1 = IO4 (next),
  SW2 = IO5 (previous)**, the user buttons (TL3330). IO4/IO5 are RTC-capable, so the buttons can wake the frame from deep sleep.
