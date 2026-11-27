from app.db.session import SessionLocal
from app.models.product import Product
from app.models.product_document import ProductDocument, DocumentChunk
from app.services.rag_ingestion import upsert_product_document

PRODUCT_SPECS = {
    "wired keyboard": {
        "title": "Standard Wired Office Keyboard: Technical Specification",
        "markdown": """# Standard Wired Office Keyboard

## Overview
A reliable full size 104 key wired USB membrane keyboard built for everyday office typing, data entry, and administrative workstations. Engineered with spill resistant drainage channels and low profile quiet keycaps.

## Technical Specifications
* **Layout:** Full size 104 key ANSI layout with dedicated numeric keypad
* **Switch Type:** Tactile rubber dome membrane with 55g actuation force
* **Connectivity:** Wired USB 2.0 Type A (1.8 meter braided cable)
* **Keycap Material:** Matte ABS with laser etched legends
* **Dimensions & Weight:** 440 mm x 135 mm x 24 mm, 520 g
* **Compatibility:** Windows 10/11, macOS, Linux (plug and play, no drivers required)

## Ergonomics & Durability
Features fold out tilt legs offering 6 degree typing angle adjustment and rated for up to 10 million keystrokes per key.

## Warranty & Box Contents
Includes keyboard unit and quick start card. Covered by a 1 year standard hardware warranty.
""",
    },
    "wireless mechanical keyboard": {
        "title": "AeroKey 75 Wireless Mechanical Keyboard: Technical Specification",
        "markdown": """# AeroKey 75 Wireless Mechanical Keyboard

## Overview
A compact 75% wireless mechanical keyboard designed for developers, writers, and quiet shared workspaces. Combines hot swappable tactile switches with dual layer silicone sound dampening foam for a muted acoustic profile.

## Technical Specifications
* **Layout:** 75% compact layout (84 keys) with dedicated function row and arrow cluster
* **Switches:** Pre lubed Silent Tactile Brown switches (45g actuation, 2.0 mm pre travel, hot swappable 3 pin/5 pin PCB)
* **Connectivity:** Tri mode (2.4 GHz USB dongle, Bluetooth 5.1 up to 3 devices, wired USB C)
* **Polling Rate:** 1000 Hz on 2.4 GHz and wired modes; 125 Hz on Bluetooth
* **Keycaps:** Double shot PBT Cherry profile keycaps (oil resistant)
* **Battery Life:** 4000 mAh rechargeable battery delivering up to 150 hours with backlighting off (35 hours with white LED backlight on)

## Acoustic & Build Design
Includes poron switch pads, bottom case silicone dampening pad, and factory lubed screw in stabilizers to eliminate hollow ping and rattle during fast typing.

## Warranty & Support
Backed by a 2 year manufacturer warranty. Includes USB C cable, 2.4 GHz receiver, keycap puller, and switch puller.
""",
    },
    "ergonomic wireless mouse": {
        "title": "SwiftNav Ergo Wireless Mouse: Technical Specification",
        "markdown": """# SwiftNav Ergo Wireless Mouse

## Overview
A contoured right handed ergonomic wireless mouse crafted to reduce wrist pronation during long work sessions. Equipped with silent micro switches and an electromagnetic smart scroll wheel.

## Technical Specifications
* **Sensor:** High precision optical tracking sensor (400 to 4000 DPI adjustable in 200 DPI steps)
* **Buttons:** 6 programmable buttons including forward/back thumb buttons and DPI toggle
* **Click Acoustics:** Silent micro switches reducing click noise by over 90%
* **Connectivity:** Bluetooth Low Energy and 2.4 GHz USB nano receiver (multi device switching button on base)
* **Battery:** Rechargeable Li Po battery via USB C; up to 70 days per full charge (1 minute quick charge gives 3 hours of use)
* **Weight:** 105 g

## Ergonomics & Surface Compatibility
Textured rubber thumb rest supports natural hand posture. Tracks reliably on wood, laminate, fabric mousepads, and matte desk surfaces.

## Warranty
2 year limited hardware warranty.
""",
    },
    "full hd webcam": {
        "title": "Lumio Core Full HD Webcam: Technical Specification",
        "markdown": """# Lumio Core Full HD Webcam

## Overview
A plug and play 1080p Full HD webcam tailored for video conferencing, remote interviews, and online teaching. Features automatic low light exposure balancing and an integrated sliding privacy cover.

## Technical Specifications
* **Video Resolution:** 1080p Full HD at 30 fps; 720p HD at 60 fps
* **Lens & Field of View:** 5 element glass lens with 78 degree diagonal field of view and fixed focus (0.5 m to 3.0 m)
* **Microphones:** Dual omni directional noise reducing microphones with 3 meter voice pickup range
* **Privacy:** Physical sliding lens shutter built into the bezel
* **Mounting:** Universal hinged monitor clip with standard 1/4 inch tripod thread
* **Cable:** Attached 1.5 meter USB A cable (UVC compliant)

## System Compatibility
Works natively with Zoom, Microsoft Teams, Google Meet, and OBS on Windows, macOS, and ChromeOS without extra software.

## Warranty
1 year limited warranty.
""",
    },
    "24 inch qhd gaming monitor": {
        "title": "Vertex G24 QHD Gaming Monitor: Technical Specification",
        "markdown": """# Vertex G24 QHD Gaming Monitor

## Overview
A 24 inch Quad HD IPS monitor built for high frame rate competitive gaming and sharp text clarity for programming. Combines a 165 Hz refresh rate with 1 ms response time and wide color gamut coverage.

## Display & Panel Specifications
* **Screen Size & Panel:** 23.8 inch Fast IPS anti glare panel (3H hardness)
* **Resolution:** 2560 x 1440 (QHD, 123 PPI pixel density)
* **Refresh Rate & Response Time:** 165 Hz native refresh rate, 1 ms (GtG) response time
* **Adaptive Sync:** AMD FreeSync Premium and NVIDIA G SYNC Compatible
* **Color & Brightness:** 99% sRGB, 90% DCI P3, 350 nits peak brightness, 1000:1 static contrast ratio, HDR10 support

## Ports & Ergonomics
* **Inputs:** 2x HDMI 2.0 (up to 144 Hz at QHD), 1x DisplayPort 1.4 (full 165 Hz at QHD), 1x 3.5 mm headphone out
* **Stand Adjustments:** Tilt (minus 5 to plus 20 degrees) and 100 x 100 mm VESA wall mount support

## Warranty
3 year advanced exchange panel and backlight warranty.
""",
    },
    "active noise canceling headphones": {
        "title": "SoundNexus H5 Active Noise Canceling Headphones: Technical Specification",
        "markdown": """# SoundNexus H5 Active Noise Canceling Headphones

## Overview
Over ear wireless headphones engineered for commuting, open offices, and flights. Uses hybrid four microphone Active Noise Canceling (ANC) to suppress low frequency ambient hum while preserving vocal clarity.

## Audio & ANC Specifications
* **Drivers:** Custom 40 mm dynamic biocellulose drivers (20 Hz to 20 kHz frequency response)
* **Noise Cancellation:** Hybrid feedforward and feedback ANC (up to 38 dB attenuation) plus Transparency Mode
* **Codecs & Connectivity:** Bluetooth 5.3 with multipoint pairing (2 devices simultaneously), AAC and SBC codecs, plus 3.5 mm wired audio jack
* **Battery & Charging:** Up to 40 hours playback with ANC on (55 hours with ANC off); 5 minute USB C fast charge provides 4 hours listening

## Comfort & Call Quality
Protein leather memory foam ear cushions and padded headband (260 g total weight). Dedicated ENC voice microphone isolates speech during calls.

## Warranty & Accessories
Includes zippered hard travel case, USB C charging cable, and 3.5 mm audio cable. 2 year warranty.
""",
    },
    "usb condenser microphone": {
        "title": "StreamVoice USB Condenser Microphone: Technical Specification",
        "markdown": """# StreamVoice USB Condenser Microphone

## Overview
A studio grade cardioid USB condenser microphone designed for podcasting, voiceovers, streaming, and clear conference calls. Captures rich 24 bit audio directly over USB while rejecting background room noise behind the mic.

## Audio & Hardware Specifications
* **Capsule:** 16 mm electret condenser capsule
* **Polar Pattern:** Cardioid (unidirectional front pickup)
* **Sample Rate & Bit Depth:** Up to 96 kHz / 24 bit studio resolution
* **Frequency Response:** 30 Hz to 18 kHz; Max SPL 120 dB
* **Onboard Controls:** Hardware analog gain dial, tap to mute capacitive sensor with LED status ring, and zero latency 3.5 mm headphone monitoring jack with volume control

## Mounting & Included Bundle
Ships pre assembled with an elastic shock mount, detachable dual layer metal pop filter, weighted desktop stand, and 2 meter braided USB C to USB A/C cable. Fits standard 3/8 inch and 5/8 inch boom arms.

## Warranty
2 year manufacturer warranty.
""",
    },
}


def seed():
    db = SessionLocal()
    try:
        products = db.query(Product).all()
        if not products:
            print("No products found in the database. Please insert products first.")
            return

        for product in products:
            lookup_key = product.name.strip().lower()
            spec = PRODUCT_SPECS.get(lookup_key)
            if not spec:
                print(f"Skipping '{product.name}' (no matching spec template found).")
                continue

            print(f"Ingesting and embedding spec sheet for: {product.name} (ID: {product.id})...")
            doc = upsert_product_document(
                db=db,
                product=product,
                title=spec["title"],
                markdown_content=spec["markdown"],
            )
            print(f"  Saved ProductDocument ID {doc.id} with {len(doc.chunks)} chunks.")

        print("\nDone! All product documents and pgvector embeddings are stored.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()