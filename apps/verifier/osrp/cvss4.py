# CVSS v4.0 vector parser. Scoring lookup is intentionally not faked:
# it requires the qualified FIRST macrovector table and test fixtures.
ALLOWED={
 "AV":{"N","A","L","P"},"AC":{"L","H"},"AT":{"N","P"},"PR":{"N","L","H"},
 "UI":{"N","P","A"},"VC":{"N","L","H"},"VI":{"N","L","H"},"VA":{"N","L","H"},
 "SC":{"N","L","H"},"SI":{"N","L","H"},"SA":{"N","L","H"},
 "E":{"X","A","P","U"},"CR":{"X","H","M","L"},"IR":{"X","H","M","L"},"AR":{"X","H","M","L"},
 "MAV":{"X","N","A","L","P"},"MAC":{"X","L","H"},"MAT":{"X","N","P"},
 "MPR":{"X","N","L","H"},"MUI":{"X","N","P","A"},"MVC":{"X","N","L","H"},
 "MVI":{"X","N","L","H"},"MVA":{"X","N","L","H"},"MSC":{"X","N","L","H"},
 "MSI":{"X","N","L","H"},"MSA":{"X","N","L","H"},"S":{"X","N","P"},
 "AU":{"X","N","Y"},"R":{"X","A","U","I"},"V":{"X","D","C"},
 "RE":{"X","L","M","H"},"U":{"X","Clear","Green","Amber","Red"}}
REQUIRED=["AV","AC","AT","PR","UI","VC","VI","VA","SC","SI","SA"]
def parse_cvss4(vector):
    parts=vector.split("/")
    if not parts or parts[0]!="CVSS:4.0": raise ValueError("vector must start CVSS:4.0")
    metrics={}
    for part in parts[1:]:
        if ":" not in part: raise ValueError("bad metric "+part)
        k,v=part.split(":",1)
        if k not in ALLOWED: raise ValueError("unknown metric "+k)
        if v not in ALLOWED[k]: raise ValueError("bad value "+part)
        if k in metrics: raise ValueError("duplicate metric "+k)
        metrics[k]=v
    missing=[k for k in REQUIRED if k not in metrics]
    if missing: raise ValueError("missing base metrics "+",".join(missing))
    return metrics
def cvss4_score(vector):
    parse_cvss4(vector)
    raise NotImplementedError("CVSS 4.0 scoring pending qualified macrovector table and fixtures; use CVSS 3.1 scorer in Ultimate 2.0 core")
