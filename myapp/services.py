from datetime import date, datetime

BLOCKED_COUNTRIES = {'NORTH KOREA', 'IRAN', 'SYRIA'}
COUNTRY_DISCOUNTS = {
    'INDIA': 20,
    'BRAZIL': 15,
    'CANEDA': 10,
    'USA': 5,
    'CHINA':5,
}
MAX_AGE = 30
MIN_PASSPORT_LENGTH = 6
VALID_ENROLLMENT_STATUSES = {'enrolled', 'active'}

def check_immigration_rules(student: dict):
    """
    Returns (eligible, discount_percentage, reason)
    """
    nationality = student.get('nationality', '').upper()
    enrollment = student.get('enrollment_status', '').lower()
    passport = student.get('passport_number', '')
    dob = student.get('dob')

    # 1. Blocked nationality
    if nationality in BLOCKED_COUNTRIES:
        return False, 0, f'Nationality {nationality} not eligible.'

    # 2. Enrollment status
    if enrollment not in VALID_ENROLLMENT_STATUSES:
        return False, 0, f'Enrollment status "{enrollment}" not valid.'

    # 3. Passport check
    if not passport or len(passport) < MIN_PASSPORT_LENGTH:
        return False, 0, 'Passport number too short or missing.'

    # 4. Age check
    if dob:
        try:
            birth_date = datetime.strptime(dob, '%Y-%m-%d').date()
            age = (date.today() - birth_date).days // 365
            if age > MAX_AGE:
                return False, 0, f'Age {age} exceeds maximum {MAX_AGE}.'
        except (ValueError, TypeError):
            return False, 0, 'Invalid date of birth format.'

    # 5. Country‑based discount
    discount = COUNTRY_DISCOUNTS.get(nationality, 0)
    if discount <= 0:
        return False, 0, f'No discount available for nationality {nationality}.'

    return True, discount, ''