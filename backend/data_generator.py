import random, uuid
from models import Technician, ServiceRequest, Location

NAMES = ["Alice Chen","Bob Martinez","Carol Singh","David Kim","Eva Patel",
         "Frank Thompson","Grace Lee","Hank Wilson","Iris Johnson","Jack Brown"]
ALL_SKILLS = ["electrical","plumbing","HVAC","carpentry","networking","solar","security","appliances"]
TITLES = ["AC unit not cooling","Water heater repair","Electrical panel inspection",
          "Network setup","Solar panel maintenance","Security camera install",
          "Kitchen appliance repair","Plumbing pipe burst","Smart home setup",
          "Generator servicing","Lighting installation","Dryer repair","Boiler maintenance"]

# New Delhi bounding box
LAT_MIN, LAT_MAX = 28.40, 28.88
LNG_MIN, LNG_MAX = 76.84, 77.35

def rand_loc():
    return Location(round(random.uniform(LAT_MIN,LAT_MAX),4),
                    round(random.uniform(LNG_MIN,LNG_MAX),4))

def generate_technicians(n=10):
    techs = []
    for i in range(n):
        skills = random.sample(ALL_SKILLS, k=random.randint(2,4))
        techs.append(Technician(
            id=str(uuid.uuid4())[:8], name=NAMES[i % len(NAMES)],
            location=rand_loc(), skills=skills,
            available=random.random() > 0.2,
            max_jobs_per_day=random.randint(3,6),
            current_job_count=random.randint(0,2),
            rating=round(random.uniform(3.5,5.0),1),
            vehicle_type=random.choice(["van","truck","motorbike"])
        ))
    return techs

def generate_requests(n=15):
    reqs = []
    for i in range(n):
        skill = random.choice(ALL_SKILLS)
        extra = random.sample([s for s in ALL_SKILLS if s != skill], k=random.randint(0,1))
        reqs.append(ServiceRequest(
            id=str(uuid.uuid4())[:8], title=random.choice(TITLES),
            location=rand_loc(), required_skills=[skill]+extra,
            priority=random.randint(1,3),
            created_at="2025-01-10T09:00:00",
            estimated_duration=round(random.uniform(1.0,4.0),1)
        ))
    return reqs