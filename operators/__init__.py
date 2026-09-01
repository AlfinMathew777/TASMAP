"""v1 scored-operator layer — tourism vertical.

four scores per operator: demand, digital, ai-visibility, investment.
opportunity = demand x (1 - combined_visibility). agents run separately
(select -> score -> ai sweep -> opportunity), all writing one sqlite db.
"""
