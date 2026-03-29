# config.py — Device Mapper Settings
# Edit this file before running the mapper.

# === Device ===
DEVICE_ID = None            # None = auto-detect. Or set to your serial e.g. "emulator-5554"
APP_PACKAGE = "com.nayax.pos"

# === Timing (seconds) — increase if your device is slow ===
LAUNCH_WAIT    = 3.0        # Wait after app launch
ACTION_PAUSE   = 1.5        # Wait after each click/navigation
SCROLL_PAUSE   = 1.0        # Wait between scrolls
BACK_PAUSE     = 1.2        # Wait after pressing back

# === Exploration Limits ===
MAX_DEPTH      = 25         # How many screens deep to explore (raised from 15)
MAX_SCROLLS    = 12         # How many times to scroll per screen (raised from 8)

# === Output Paths ===
OUTPUT_DIR       = "output"
SCREENSHOT_DIR   = "output/screenshots"
MAP_FILE         = "output/map.json"
TEST_HELPERS_FILE = "output/test_helpers.py"

# === Known Navigation Hints (learned from screen recording) ===
# These are real screens discovered manually that the mapper should find
# automatically now with the drawer-recovery fix in main.py.
# Listed here for documentation and future reference.
#
# Side Drawer (opened via ≡ hamburger, resource: Other.TopBarMenuBtn):
#   ├── Reports
#   │     ├── POS X
#   │     ├── POS Z          (list of Z-reports by date)
#   │     ├── POS Reports
#   │     └── Advanced Reports → Available Reports (POS Report, Products)
#   ├── Last Transactions    (search bar, Last 24h list, tap row → Document detail)
#   ├── Incoming Payment
#   ├── Gift Card Balance
#   ├── Prepaid Card Balance
#   ├── Attendance Clock
#   ├── ECR Management
#   │     ├── Catalog Management
#   │     │     ├── Categories   (list with + button)
#   │     │     ├── Products     (list, tap item → Item to Edit form)
#   │     │     └── Import Products
#   │     └── Employee Management
#   │           ├── Customers
#   │           ├── Use Exchange Note
#   │           ├── Support
#   │           └── ECR Settings
#   ├── Close Trading Day
#   ├── Log Out
#   └── Language
#
# Bottom Nav Tabs (still unexplored — tap each tab icon):
#   ├── Catalog  (already mapped)
#   ├── Keypad
#   ├── Tables
#   └── Orders
