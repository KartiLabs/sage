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
