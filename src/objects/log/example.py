from datetime import datetime
from pm4py.objects.log.obj import Event
from hierarchical_instance import HierarchicalInstance
from hierarchical_case import HierarchicalCase
from hierarchical_log import HierarchicalLogFactory
from hierarchical_instance import HierarchicalInstanceFactory


events = [
    Event({'concept:instance': 'po-123', 'concept:name': 'Process Order',
     'lifecycle:transition': 'start', 'time:timestamp': datetime(2023, 1, 10, 9, 0)}),
    Event({'concept:instance': 'po-123', 'concept:name': 'Process Order',
     'lifecycle:transition': 'complete', 'time:timestamp': datetime(2023, 1, 10, 9, 30)})
]


instancelv1_1 = HierarchicalInstanceFactory.from_events(events)
instancelv1_2 = HierarchicalInstanceFactory.from_attributes(
    concept_name='Validate Order', hierarchy_level=0,
                         start_timestamp=datetime(2023, 1, 8, 6, 45),
                         complete_timestamp=datetime(2023, 1, 9, 5, 35),
                         concept_instance=str(2))
instancelv1_3 = HierarchicalInstanceFactory.from_attributes(concept_name='Validate Order',
                                                            hierarchy_level=0,
                         start_timestamp=datetime(2023, 1, 9, 5, 36),
                         complete_timestamp=datetime(2023, 1, 9, 5, 42),
                         concept_instance=str(3))
instancelv1_4 = HierarchicalInstanceFactory.from_attributes(concept_name='Validate Order',
                                                            hierarchy_level=0,
                         start_timestamp=datetime(2023, 1, 9, 5, 40),
                         complete_timestamp=datetime(2023, 1, 9, 6, 35),
                         concept_instance=str(4))
instancelv2_1 = HierarchicalInstanceFactory.from_hinstances([instancelv1_1, instancelv1_2, instancelv1_3],
                                                            concept_name='Payment')

case1 = HierarchicalCase(
    concept_name="Case_XYZ_1",
    instances=[instancelv1_2],
    hierarchy_level=0
)

case2 = HierarchicalCase(
    concept_name="Case_XYZ_2",
    instances=[instancelv1_3],
)

for instance in [instancelv1_4]:
    instance.case_concept_name = "Case_XYZ_3"

case3 = HierarchicalCase(
    instances=[instancelv1_4],
)

case4 = HierarchicalCase(instances=[instancelv2_1])

# print(case3.instances)
# print(case3.relations)
case3.add_hinstance(instancelv1_4)
# print(case3.instances)
# print(case3.relations)
# case3.remove_instance('4')
# print(case3.instances)
# print(case3.relations)
# case3.visualize()


# Create a log and add cases
log1 = HierarchicalLogFactory()

log2 = HierarchicalLogFactory.from_hcases(
    hcases=[case2, case3],
    hierarchy_level=0  # optional, will be inferred from cases if not provided
)

log1.add_hcases([case1, case2])

# Access cases
print(f"Log has {len(log1)} cases at level {log1.level}")
for case in log1:
    print(f"Case: {case.concept_name}")

# Get a specific case
specific_case = log1.case_map["Case1"]


# Remove a case
log1.remove_case("Case1")
print(f"Cases after removal: {[case.concept_name for case in log.cases]}")

# Try removing non-existent case (will just log warning)
log1.remove_case("NonExistentCase")

#
#
# case8 = HierarchicalCase("Case8", 1, [HierarchicalInstance("DuplicateInstance")])
# case9 = HierarchicalCase("Case9", 1, [HierarchicalInstance("DuplicateInstance")])
#
# try:
#     log.add_cases([case8, case9])
# except ValueError as e:
#     print(f"Error: {e}")  # Duplicate instance ID found
#
#
# # Create log with explicit level
# log3 = HierarchicalLog(level=3)
#
# try:
#     # Try adding case with different level
#     case10 = HierarchicalCase("Case10", 4, [])
#     log3.add_cases([case10])
# except ValueError as e:
#     print(f"Error: {e}")  # Log level doesn't match case level
#
#
# # Create empty log
# empty_log = HierarchicalLog()
# print(f"Empty log level: {empty_log.level}")  # None
# print(f"Empty log cases: {len(empty_log)}")  # 0
#
#
# try:
#     # Case with missing level
#     bad_case1 = HierarchicalCase("BadCase1", None, [])
#     log.add_cases([bad_case1])
# except ValueError as e:
#     print(f"Error: {e}")  # All cases must have a defined level
#
# try:
#     # Cases with different levels
#     case5 = HierarchicalCase("Case5", 1, [])
#     case6 = HierarchicalCase("Case6", 2, [])
#     log.add_cases([case5, case6])
# except ValueError as e:
#     print(f"Error: {e}")  # All cases must have the same level
#
# try:
#     # Duplicate case ID
#     case7 = HierarchicalCase("Case1", 1, [])  # Same ID as existing case1
#     log.add_cases([case7])
# except ValueError as e:
#     print(f"Error: {e}")  # Duplicate case ID found





