"""
Knowledge base for the in-app Help Assistant.

Each entry is a how-to answer for one task in the system. "keywords" are the
words a staff member is likely to type when asking about that task - the
assistant matches a question against these to find the best answer, with no
internet connection or AI service required.

To teach the assistant something new, just add another dict to KB below.
"""

KB = [
    {
        "id": "checkin",
        "title": "Check in a new guest",
        "keywords": ["check", "in", "checkin", "new", "guest", "arrive", "arrival", "register"],
        "answer": (
            "To check in a guest:\n"
            "1. Go to Rooms / Front Desk.\n"
            "2. Click a room that is green (Available).\n"
            "3. Pick a returning guest from the list, or type a new guest's name and phone number.\n"
            "4. Choose Overnight or Short-stay, enter how many guests, and take a deposit if one is paid.\n"
            "5. Click Check in. The room turns red (Occupied) and a bill starts automatically."
        ),
    },
    {
        "id": "checkout",
        "title": "Check out a guest",
        "keywords": ["check", "out", "checkout", "leave", "leaving", "departure", "settle", "bill", "pay"],
        "answer": (
            "To check out a guest:\n"
            "1. Go to Rooms / Front Desk and click the occupied (red) room.\n"
            "2. Look at the bill at the top of the page - room charge, bar charges, and any balance owed.\n"
            "3. If there is a balance, it must be paid first - the system will not let you check out "
            "while money is still owed (unless it's a corporate account).\n"
            "4. Once the balance shows GH\u20b5 0.00, click Check out.\n"
            "5. The room turns purple (Dirty) until housekeeping marks it cleaned and ready again."
        ),
    },
    {
        "id": "extend_stay",
        "title": "Extend a guest's stay",
        "keywords": ["extend", "extra", "hours", "longer", "stay", "late"],
        "answer": (
            "To extend a stay:\n"
            "1. Go to the guest's room page (Rooms / Front Desk \u2192 click the occupied room).\n"
            "2. Under the current guest's details, find the 'Extend stay' box.\n"
            "3. Type how many extra hours, then click Extend stay.\n"
            "4. The extra-hour fee for that room is added to the bill automatically."
        ),
    },
    {
        "id": "bar_charge_room",
        "title": "Add a bar order / drinks to a guest's room bill",
        "keywords": ["bar", "drink", "order", "charge", "room", "kitchen", "food", "meal", "snack"],
        "answer": (
            "To add a bar or kitchen order to a room's bill:\n"
            "1. Go to Bar POS.\n"
            "2. Choose the product and quantity.\n"
            "3. Tick 'Charge to room' and select the guest's room number.\n"
            "4. Click Record sale. It's added to that room's bill, not paid in cash right away."
        ),
    },
    {
        "id": "bar_sell_walkin",
        "title": "Record a walk-in bar sale (not charged to a room)",
        "keywords": ["bar", "sell", "sale", "walk-in", "walkin", "cash", "momo", "customer"],
        "answer": (
            "For a bar customer who is not a hotel guest:\n"
            "1. Go to Bar POS.\n"
            "2. Choose the product and quantity.\n"
            "3. Leave 'Charge to room' unticked.\n"
            "4. Choose the payment method (Cash or Mobile Money).\n"
            "5. Click Record sale."
        ),
    },
    {
        "id": "bar_restock",
        "title": "Add a new bar product or restock an existing one",
        "keywords": ["bar", "product", "add", "new", "stock", "restock", "intake", "supplier", "crate"],
        "answer": (
            "To add a brand-new product: go to Bar POS \u2192 'Add product' \u2192 fill in name, price, and "
            "starting stock \u2192 Add product. (Owner/Manager only.)\n\n"
            "To add more stock of something you already sell: go to Bar POS \u2192 'Stock intake' \u2192 choose "
            "the product, how many you received, and the cost \u2192 Log intake. This increases the stock "
            "count automatically."
        ),
    },
    {
        "id": "low_stock",
        "title": "What does the low stock warning mean?",
        "keywords": ["low", "stock", "warning", "alert", "running", "out"],
        "answer": (
            "A yellow low-stock warning appears on the Bar POS page when a product's quantity falls to or "
            "below its 'low-stock threshold' (set when the product was added). It just means it's time to "
            "reorder - sales are not blocked, but you should restock soon using Bar POS \u2192 Stock intake."
        ),
    },
    {
        "id": "reservation",
        "title": "Reserve a room in advance",
        "keywords": ["reserve", "reservation", "book", "booking", "advance", "future"],
        "answer": (
            "To reserve a room for a future date:\n"
            "1. Go to Bookings.\n"
            "2. Fill in the room, guest, and the check-in/check-out dates.\n"
            "3. Add a deposit if one was paid, and choose where the booking came from (walk-in, phone, etc).\n"
            "4. Click Reserve. The room shows as Reserved (yellow) until the guest actually checks in."
        ),
    },
    {
        "id": "cancel_booking",
        "title": "Cancel a booking or mark a no-show",
        "keywords": ["cancel", "no-show", "noshow", "booking", "reservation"],
        "answer": (
            "On the Bookings page, find the reservation in the list.\n"
            "- Click Cancel if the guest called to cancel - you'll be asked to type a reason.\n"
            "- Click No-show if the guest simply never arrived.\n"
            "Either way, the room becomes available again automatically."
        ),
    },
    {
        "id": "guest_flag",
        "title": "Mark a guest as VIP or blacklist/flag them",
        "keywords": ["vip", "blacklist", "flag", "ban", "problem", "guest"],
        "answer": (
            "Go to Guests, open the guest's profile, then:\n"
            "- Click 'Mark VIP' to tag a guest the guesthouse wants to recognise.\n"
            "- Click 'Flag guest' to blacklist them - you'll be asked for a reason. Front-desk staff will "
            "see a warning if that guest is checked in again.\n"
            "(Owner/Manager only.)"
        ),
    },
    {
        "id": "room_ready",
        "title": "Mark a room cleaned and ready",
        "keywords": ["clean", "cleaned", "ready", "dirty", "housekeeping", "turnover"],
        "answer": (
            "After a guest checks out, the room shows purple (Dirty). Once housekeeping has cleaned it:\n"
            "1. Go to Rooms / Front Desk and click that room.\n"
            "2. Click 'Mark cleaned & ready'.\n"
            "3. The room turns green (Available) and can be sold again."
        ),
    },
    {
        "id": "fault_report",
        "title": "Report a broken item or maintenance issue",
        "keywords": ["fault", "broken", "repair", "maintenance", "fix", "issue", "problem", "ac", "tap"],
        "answer": (
            "On any room's page, scroll to 'Report a fault', describe the issue, and tick 'Take room out "
            "of service now' if guests should not be put in that room. Click Report issue.\n"
            "A Manager or the Owner later marks it fixed from the same room page and records the repair cost."
        ),
    },
    {
        "id": "expense",
        "title": "Record an expense (fuel, electricity, supplies, etc)",
        "keywords": ["expense", "expenses", "cost", "fuel", "electricity", "ecg", "water", "bill", "spend"],
        "answer": (
            "Go to Expenses, choose a category, enter the amount and a short description, and attach a "
            "photo of the receipt if you have one. Click Save expense. It's added to the business's running "
            "costs automatically. (Owner/Manager only.)"
        ),
    },
    {
        "id": "shift",
        "title": "Close my shift / hand over to the next staff member",
        "keywords": ["shift", "handover", "hand", "over", "close", "end", "cash", "count"],
        "answer": (
            "Go to Shift Handover, enter when your shift started, and click 'File handover report'. The "
            "system automatically totals the cash, Mobile Money, bar sales, occupied rooms, and unpaid "
            "balances for your shift. The next staff member on duty should open the same page and click "
            "'Sign off' once they've reviewed it."
        ),
    },
    {
        "id": "reports",
        "title": "View reports or export them to Excel/CSV",
        "keywords": ["report", "reports", "export", "csv", "excel", "profit", "revenue", "income"],
        "answer": (
            "Go to Reports (Owner/Manager only). Choose a date range and click Apply to see room revenue, "
            "bar revenue, expenses, and net profit for that period. Click 'Export CSV' to download a file "
            "that opens directly in Excel."
        ),
    },
    {
        "id": "staff_account",
        "title": "Create or disable a staff account",
        "keywords": ["staff", "account", "user", "create", "add", "employee", "login", "username"],
        "answer": (
            "Only the Owner can do this. Go to Staff Accounts, fill in a username, full name, role, and a "
            "temporary password, then click Create account. To stop someone from logging in without "
            "deleting their history, click 'Disable' next to their name instead."
        ),
    },
    {
        "id": "settings",
        "title": "Change the guesthouse name, Wi-Fi password, or logo",
        "keywords": ["settings", "name", "logo", "wifi", "receipt", "footer", "business", "profile"],
        "answer": (
            "Only the Owner can do this. Go to Settings, update the guesthouse name, phone number, Wi-Fi "
            "password, receipt footer message, or upload a logo, then click Save."
        ),
    },
    {
        "id": "password",
        "title": "Change my own password",
        "keywords": ["password", "change", "forgot", "reset", "login"],
        "answer": (
            "Click 'Change password' next to your name in the top bar. You'll need your current password "
            "plus a new one (at least 8 characters). If you've genuinely forgotten your password and can't "
            "log in at all, ask the Owner to disable and recreate your account from Staff Accounts."
        ),
    },
    {
        "id": "audit_log",
        "title": "View the audit log",
        "keywords": ["audit", "log", "history", "who", "did", "trace", "record"],
        "answer": (
            "Only the Owner can see this. Go to Audit Log to see a permanent record of every sensitive "
            "action - logins, check-ins/outs, cancellations, discounts, and settings changes - along with "
            "who did it and when. Nothing in this log can be edited or deleted, by anyone."
        ),
    },
    {
        "id": "room_colors",
        "title": "What do the room colors/statuses mean?",
        "keywords": ["color", "colour", "status", "green", "red", "yellow", "purple", "mean"],
        "answer": (
            "Green = Available (room is empty and clean, ready to sell).\n"
            "Red = Occupied (a guest is currently staying there).\n"
            "Yellow = Reserved (booked in advance, guest hasn't arrived yet).\n"
            "Purple = Dirty (guest just checked out, needs cleaning before resale).\n"
            "Grey/blue = Maintenance (room is out of service due to a reported fault)."
        ),
    },
]


def search_kb(question, top_n=3):
    """Very small keyword matcher - no AI model needed, works fully offline.

    Scores each KB entry by how many of its keywords (and title words)
    appear in the question, and returns the best matches.
    """
    q_words = set(_tokenize(question))
    if not q_words:
        return []

    scored = []
    for entry in KB:
        entry_words = set(entry["keywords"]) | set(_tokenize(entry["title"]))
        overlap = q_words & entry_words
        if overlap:
            scored.append((len(overlap), entry))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [entry for _, entry in scored[:top_n]]


def _tokenize(text):
    cleaned = "".join(c.lower() if c.isalnum() else " " for c in text)
    return [w for w in cleaned.split() if len(w) > 1]
