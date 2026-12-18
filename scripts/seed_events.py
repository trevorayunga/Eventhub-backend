import sys
from datetime import datetime, timedelta, timezone

from app.db.session import SessionLocal
from app.models.category import Category
from app.models.event import Event
from app.models.user import User

EAT = timezone(timedelta(hours=3))

# title, venue, days from today, capacity, category number
SAMPLES = [
    ("Nairobi Python Meetup", "iHub", 7, 60, 0),
    ("React Workshop", "Moringa School", 10, 40, 0),
    ("Jazz Night", "Alliance Francaise", 12, 150, 1),
    ("Acoustic Sunday", "Karura Forest", 16, 80, 1),
    ("Charity Fun Run", "Uhuru Gardens", 20, 300, 2),
    ("Five-a-side Tournament", "Ligi Ndogo Grounds", 24, 100, 2),
    ("Startup Pitch Evening", "Nairobi Garage", 28, 90, 0),
    ("Food and Music Festival", "Ngong Racecourse", 33, 500, 1),
]


def main(email):
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == email).first()  # ASSUMED: User.email
        if user is None:
            sys.exit("No such user. Register and log in on the site first.")
        if user.role == "user":
            user.role = "organizer"

        categories = db.query(Category).order_by(Category.id).all()
        if not categories:
            # ASSUMED: Category only requires a name
            categories = [Category(name=n) for n in ("Tech", "Music", "Sports")]
            db.add_all(categories)
            db.flush()

        for title, venue, days, capacity, number in SAMPLES:
            if db.query(Event).filter(Event.title == title).first():
                continue
            start = (datetime.now(EAT) + timedelta(days=days)).replace(
                hour=17, minute=0, second=0, microsecond=0
            )
            db.add(Event(
                title=title,
                description=f"Sample event: {title}.",
                venue=venue,
                start_time=start,
                end_time=start + timedelta(hours=3),
                capacity=capacity,
                organizer_id=user.id,
                category_id=categories[number % len(categories)].id,
            ))
            print("added:", title)
        db.commit()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m scripts.seed_events you@example.com")
    main(sys.argv[1])
