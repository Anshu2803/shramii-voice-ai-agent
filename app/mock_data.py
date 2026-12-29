"""Mock data only: 10 visits tomorrow, 3 technicians, 4 on the waiting list."""

TECHNICIANS = [
    {"id": "T1", "name": "Ramesh", "skills": ["fridge", "washing_machine"]},
    {"id": "T2", "name": "Imran", "skills": ["ac", "geyser"]},
    {"id": "T3", "name": "Suresh", "skills": ["tv", "microwave", "fridge"]},
]

SLOTS = ["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"]

# 10 booked visits. Each (technician, slot) pair is unique - enforced in
# PostgreSQL by a UNIQUE constraint and in the scheduler by a taken-set.
VISITS = [
    {"visit_id": "V01", "customer": "Asha Verma", "phone": "+91-9000000001", "appliance": "fridge", "technician": "T1", "slot": "09:00-11:00"},
    {"visit_id": "V02", "customer": "Rohit Singh", "phone": "+91-9000000002", "appliance": "ac", "technician": "T2", "slot": "09:00-11:00"},
    {"visit_id": "V03", "customer": "Meena Iyer", "phone": "+91-9000000003", "appliance": "tv", "technician": "T3", "slot": "09:00-11:00"},
    {"visit_id": "V04", "customer": "Karan Patel", "phone": "+91-9000000004", "appliance": "washing_machine", "technician": "T1", "slot": "11:00-13:00"},
    {"visit_id": "V05", "customer": "Sunita Rao", "phone": "+91-9000000005", "appliance": "geyser", "technician": "T2", "slot": "11:00-13:00"},
    {"visit_id": "V06", "customer": "Vikram Das", "phone": "+91-9000000006", "appliance": "microwave", "technician": "T3", "slot": "11:00-13:00"},
    {"visit_id": "V07", "customer": "Priya Nair", "phone": "+91-9000000007", "appliance": "fridge", "technician": "T1", "slot": "14:00-16:00"},
    {"visit_id": "V08", "customer": "Arjun Mehta", "phone": "+91-9000000008", "appliance": "ac", "technician": "T2", "slot": "14:00-16:00"},
    {"visit_id": "V09", "customer": "Divya Joshi", "phone": "+91-9000000009", "appliance": "fridge", "technician": "T3", "slot": "14:00-16:00"},
    {"visit_id": "V10", "customer": "Nikhil Shah", "phone": "+91-9000000010", "appliance": "washing_machine", "technician": "T1", "slot": "16:00-18:00"},
]

WAITING_LIST = [
    {"customer": "Farah Khan", "phone": "+91-9000000011", "appliance": "fridge", "preferred_slot": "09:00-11:00"},
    {"customer": "Gopal Yadav", "phone": "+91-9000000012", "appliance": "ac", "preferred_slot": "11:00-13:00"},
    {"customer": "Lata Mishra", "phone": "+91-9000000013", "appliance": "tv", "preferred_slot": "14:00-16:00"},
    {"customer": "Manish Gupta", "phone": "+91-9000000014", "appliance": "geyser", "preferred_slot": "16:00-18:00"},
]
