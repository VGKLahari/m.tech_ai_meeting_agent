from datetime import datetime, timedelta


def parse_deadline(deadline_text: str):
    if not deadline_text:
        return None

    deadline_text = deadline_text.lower().strip()
    today = datetime.now()

    # today
    if "today" in deadline_text:
        return today.strftime("%Y-%m-%d")

    # tomorrow
    if "tomorrow" in deadline_text:
        return (today + timedelta(days=1)).strftime("%Y-%m-%d")

    # weekdays
    days_map = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6
    }

    for day_name, day_num in days_map.items():
        if day_name in deadline_text:
            current_day = today.weekday()
            diff = (day_num - current_day + 7) % 7

            if diff == 0:
                diff = 7

            target_date = today + timedelta(days=diff)
            return target_date.strftime("%Y-%m-%d")

    return deadline_text  # fallback