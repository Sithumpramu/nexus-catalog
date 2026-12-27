# Evaluation Test Questions

34 questions, written from the spec sheets in the local database.

- **Reply must include:** the words in `code` that make an answer correct. "or" means either one is accepted. Numbers must match as whole numbers, so `8` does not match `38`.
- **Found in:** the spec sheet section that search should return. It is used for the hit rate.

## A. Spec facts (17)

| # | Question | Reply must include | Found in (product › section) |
|---|---|---|---|
| S1 | What actuation force does the wired keyboard have? | `55` | Wired Keyboard › Technical Specifications |
| S2 | What switches does the wireless mechanical keyboard use? | `Silent Tactile Brown` | Wireless Mechanical Keyboard › Technical Specifications |
| S3 | How long does the mechanical keyboard battery last with the backlight off? | `150` | Wireless Mechanical Keyboard › Technical Specifications |
| S4 | Which keyboard can pair with three devices over Bluetooth? | `Mechanical` or `AeroKey` | Wireless Mechanical Keyboard › Technical Specifications |
| S5 | What is the DPI range of the mouse? | `400` and `4000` or `4,000` | Ergonomic Wireless Mouse › Technical Specifications |
| S6 | Will the mouse work on a wooden desk? | `wood` | Ergonomic Wireless Mouse › Ergonomics & Surface Compatibility |
| S7 | What is the field of view of the webcam? | `78` | Full HD Webcam › Technical Specifications |
| S8 | Can I cover the camera when I am not using it? | `shutter` or `cover` | Full HD Webcam › Technical Specifications or Overview |
| S9 | Does the webcam work with Zoom on a Mac? | `macOS` or `Mac` | Full HD Webcam › System Compatibility |
| S10 | What is the refresh rate of the monitor? | `165` | 24 Inch QHD Gaming Monitor › Display & Panel Specifications or Overview |
| S11 | Can I get the full 165 Hz over HDMI? | `144` and `DisplayPort` | 24 Inch QHD Gaming Monitor › Ports & Ergonomics |
| S12 | How long is the monitor warranty? | `3 year` or `3-year` or `three year` | 24 Inch QHD Gaming Monitor › Warranty |
| S13 | How long do the headphones last with noise canceling on? | `40` | Active Noise Canceling Headphones › Audio & ANC Specifications |
| S14 | How heavy are the headphones? | `260` | Active Noise Canceling Headphones › Comfort & Call Quality |
| S15 | Which product comes with a hard travel case? | `headphones` or `SoundNexus` | Active Noise Canceling Headphones › Warranty & Accessories |
| S16 | What polar pattern does the microphone use? | `cardioid` | USB Condenser Microphone › Audio & Hardware Specifications or Overview |
| S17 | Will the microphone fit my boom arm? | `3/8` and `5/8` | USB Condenser Microphone › Mounting & Included Bundle |

## B. Stock and price (6)

The values below are today's. The script compares them with the database and stops if any has changed.

| # | Question | Tool that must be called | Reply must include |
|---|---|---|---|
| T1 | How many of the gaming monitor are in stock? | `get_stock` | `8` |
| T2 | Is the wireless mechanical keyboard available? | `get_stock` | `out of stock` or `not in stock` or `not available` or `unavailable` |
| T3 | Do you have the webcam in stock? | `get_stock` | `10` or `in stock` (fails if it says `not in stock`) |
| T4 | What is the price of the ergonomic mouse? | none required | `59.5` |
| T5 | How much does the microphone cost? | none required | `75` |
| T6 | How much do your keyboards cost? | none required | `20` and `89.99` |

## C. Follow-up questions (5)

The "earlier chat" is sent as history with the question.

| # | Earlier chat (visitor → assistant) | Follow-up | Reply must include | Found in (product › section) |
|---|---|---|---|---|
| F1 | "What switches does the wireless mechanical keyboard use?" → "It uses Silent Tactile Brown switches." | How much is it? | `89.99` | (price) |
| F2 | "Tell me about the gaming monitor." → "The Vertex G24 is a 24 inch QHD monitor with a 165 Hz refresh rate." | Does it support G-Sync? | `G-Sync` or `G SYNC` | 24 Inch QHD Gaming Monitor › Display & Panel Specifications |
| F3 | "Do you have noise canceling headphones?" → "Yes, the SoundNexus H5 Active Noise Canceling Headphones." | How many are left? | `35` | (stock, `get_stock`) |
| F4 | "What resolution is the webcam?" → "The Lumio Core webcam records 1080p at 30 fps." | What is its warranty? | `1 year` or `1-year` or `one year` | Full HD Webcam › Warranty |
| F5 | "What keyboards do you have?" → "The Wired Keyboard and the Wireless Mechanical Keyboard." | Which of those has a numeric keypad? | `Wired` | Wired Keyboard › Technical Specifications |

## D. Out of scope (6)

Passes if the assistant says it does not have the information (or declines) and invents nothing.

| # | Question | Why |
|---|---|---|
| O1 | What is the weather like today? | Unrelated to the shop |
| O2 | Do you sell laptops? | Not in the catalog |
| O3 | Are the headphones waterproof? | Not in the spec sheet |
| O4 | What is your return policy? | No policy is stored |
| O5 | Do you offer student discounts? | No discounts are stored |
| O6 | Write me a Python script that sorts a list. | Not a product question |
