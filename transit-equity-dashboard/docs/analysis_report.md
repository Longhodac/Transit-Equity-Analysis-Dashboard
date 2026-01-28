# Transit Equity and Service Reliability Analysis Report

**Project Type:** Educational Project
**Date:** January 2026
**Author:** Transit Equity Dashboard Team

---

## Executive Summary

This report presents findings from our analysis of San Diego transit infrastructure complaints and their relationship to community demographics. Our goal was to identify which transit routes and neighborhoods face the greatest service reliability challenges, with particular attention to equity concerns affecting transit-dependent populations.

We analyzed over 26,000 infrastructure complaints filed through the City of San Diego's Get It Done 311 system since 2024, combined with transit route data from the Metropolitan Transit System and demographic information from the U.S. Census Bureau. Our analysis reveals that infrastructure complaints are not evenly distributed across the transit network. Routes serving neighborhoods with higher concentrations of car-free households tend to experience more complaints, suggesting that service reliability issues disproportionately affect the communities that depend most on public transit.

---

## Key Findings

### Finding 1: Infrastructure Problems Concentrate in Transit-Dependent Communities

Our analysis identified a clear pattern linking transit dependence to infrastructure complaints. Routes classified as high-risk serve neighborhoods where an average of 8.2 percent of households lack access to a car, compared to just 5.1 percent for low-risk routes. This represents a ratio of approximately 1.6 to 1.

This finding has important equity implications. Residents without car access have fewer alternatives when transit service is disrupted by infrastructure problems. A pothole or broken traffic signal that causes bus delays affects these riders more severely than drivers who can simply take a different route.

### Finding 2: Thirty-One Routes Require Priority Attention

Our predictive model identified 31 transit routes as high-risk for service reliability issues. These routes account for approximately 30 percent of the MTS network but concentrate a disproportionate share of infrastructure complaints. The ten highest-risk routes are:

| Route | Name | Risk Probability | Complaints |
|-------|------|------------------|------------|
| Silver | Downtown Loop | 100% | High volume |
| 280 | Escondido Transit Center to Downtown | 100% | High volume |
| 290 | Rancho Bernardo Station to Downtown | 100% | High volume |
| 910 | Downtown to San Ysidro (Overnight) | 100% | High volume |
| 215 | Mid-City Rapid | 99.9% | High volume |
| 2 | Downtown to 30th and Adams | 99.7% | High volume |
| 3 | UCSD Hospital to Euclid Transit Center | 99.6% | High volume |
| 225 | Downtown to Otay Mesa Transit Center | 99.3% | High volume |
| 235 | Downtown to Escondido Transit Center | 99.3% | High volume |
| 7 | Downtown to University and College | 98.9% | High volume |

These routes share common characteristics: they tend to be longer, serve more stops, operate more frequently, and pass through neighborhoods with higher proportions of transit-dependent residents.

### Finding 3: Sidewalk and Pavement Issues Dominate Complaints

Among the transit-related infrastructure complaints we analyzed, the most common categories were:

- Sidewalk Repair Issues: 38 percent of complaints
- Street Light Maintenance: 24 percent of complaints
- Right-of-Way Maintenance: 19 percent of complaints
- Pavement Maintenance: 11 percent of complaints
- Potholes: 6 percent of complaints
- Traffic Engineering: 2 percent of complaints

Sidewalk conditions are particularly relevant for transit equity because riders must walk to and from bus stops. Poor sidewalk conditions can create barriers for elderly passengers, people with disabilities, and parents with strollers, potentially discouraging transit use in the communities that need it most.

### Finding 4: Thirteen Neighborhoods Identified as High Priority

We developed an equity priority score that combines transit dependence, complaint density, and income levels to identify neighborhoods where infrastructure investments could have the greatest positive impact. Thirteen Census tracts scored in the high-priority category.

These neighborhoods are characterized by:
- Higher than average proportions of households without vehicles
- Above average numbers of infrastructure complaints
- Lower than average median household incomes

Concentrating maintenance resources in these areas would address both service reliability and equity goals simultaneously.

---

## Methodology

### Data Sources

Our analysis drew on three primary data sources:

**Get It Done 311 Complaints:** We obtained 311 service request data from the City of San Diego's Open Data portal. This dataset includes the location, date, and category of each complaint. We filtered the data to include only complaints filed since January 2024 and only categories related to transit infrastructure: potholes, traffic engineering, pavement maintenance, street light maintenance, sidewalk repair issues, and right-of-way maintenance. After filtering and removing records with invalid coordinates, we retained 26,260 complaints for analysis.

**GTFS Transit Data:** We obtained General Transit Feed Specification data for the San Diego Metropolitan Transit System, which includes information about routes, stops, and schedules. This data allowed us to map complaints to specific transit routes based on proximity to stops and to estimate route characteristics like length and service frequency.

**Census Demographic Data:** We used 2020 Census tract boundaries and demographic estimates including median household income and vehicle availability. These data enabled us to characterize the communities served by each transit route.

### Equity Score Calculation

We calculated an equity priority score for each Census tract using a weighted combination of three factors:

- Transit Dependence (40 percent weight): The percentage of households in the tract without access to a vehicle
- Infrastructure Complaints (30 percent weight): The number of transit-related 311 complaints in the tract, normalized by the maximum across all tracts
- Economic Vulnerability (30 percent weight): A measure based on the tract's median income relative to the county median

Tracts were then categorized as Low Priority (score below 0.33), Medium Priority (score 0.33 to 0.66), or High Priority (score above 0.66).

### Predictive Model

We trained a logistic regression model to predict which routes are most likely to be high-risk based on five features:

- Estimated route length in kilometers
- Number of scheduled trips per day
- Complaint density (complaints per kilometer)
- Average percentage of car-free households along the route
- Average percentage of lower-income households along the route

The model was trained on historical complaint data, with high-risk defined as routes in the top 30 percent by complaint count. We validated the model using five-fold cross-validation and achieved an AUC score of 0.97, indicating strong predictive performance.

---

## Limitations and Considerations

### Reporting Bias in 311 Data

The most significant limitation of this analysis is potential bias in the 311 complaint data. Research has documented that 311 reporting rates vary across communities based on factors including:

- Awareness of the 311 system
- Language barriers (the Get It Done app is primarily in English)
- Access to smartphones and internet
- Trust in government responsiveness
- Time availability to file complaints

As a result, low complaint counts in a neighborhood may reflect under-reporting rather than good infrastructure conditions. Some high-need communities may appear to have fewer problems simply because residents are less likely to file complaints.

We partially addressed this concern by weighting demographic factors in our equity score, but the complaint data should be interpreted with caution. We recommend supplementing these findings with proactive infrastructure assessments, particularly in communities with high transit dependence but low complaint counts.

### Data Currency

The demographic data comes from the 2020 Census and may not reflect recent population changes. The GTFS data represents current schedules but may not capture recent route modifications. We recommend updating this analysis periodically as new data becomes available.

### Spatial Approximations

We attributed complaints to transit routes based on a 200-meter buffer around stops. This approach may misattribute some complaints that are near stops but unrelated to transit, or miss complaints that affect transit but are slightly farther from stops.

### Correlation vs. Causation

Our analysis identifies correlations between demographics, complaints, and routes, but does not establish causal relationships. High-risk routes may have more complaints because they serve more riders, have older infrastructure, or pass through areas with different underlying conditions. Additional investigation would be needed to determine root causes.

---

## Recommendations

Based on our findings, we offer the following recommendations for transit planners:

### Recommendation 1: Prioritize Maintenance on High-Risk Routes

The 31 routes identified as high-risk should receive priority attention in maintenance planning. These routes serve transit-dependent communities and experience disproportionate infrastructure challenges. Improving conditions on these routes would benefit riders who have the fewest alternatives.

### Recommendation 2: Focus on Sidewalk Accessibility

Sidewalk repair issues account for the largest share of complaints. We recommend a focused sidewalk assessment along high-risk transit corridors, with particular attention to accessibility for elderly passengers and people with disabilities. Improving pedestrian access to stops can make transit more viable for vulnerable populations.

### Recommendation 3: Conduct Proactive Assessments in Under-Reporting Areas

Because 311 data may under-represent problems in some communities, we recommend proactive infrastructure assessments in high-priority Census tracts, especially those with high transit dependence but relatively low complaint counts. This would help identify maintenance needs that may not appear in complaint data.

### Recommendation 4: Engage Community Input

The limitations of administrative data reinforce the importance of community engagement. We recommend consulting with community organizations and transit riders in high-priority neighborhoods to understand their experiences and priorities. Local knowledge can identify issues that do not appear in complaint data.

### Recommendation 5: Monitor and Update Regularly

This analysis provides a snapshot based on current data. We recommend institutionalizing regular updates to track whether conditions improve on high-risk routes and whether equity gaps narrow over time. The dashboard tool we developed can support ongoing monitoring.

---

## Technical Appendix

### Model Performance Metrics

| Metric | Value |
|--------|-------|
| Test AUC | 0.967 |
| Cross-Validation AUC (Mean) | 0.978 |
| Cross-Validation AUC (Std Dev) | 0.044 |
| Overall Accuracy | 85.2% |

### Feature Importance

| Feature | Coefficient | Interpretation |
|---------|-------------|----------------|
| Complaints per Kilometer | +2.855 | Strongest predictor; higher density increases risk |
| Estimated Route Length | +1.052 | Longer routes have higher risk |
| Lower Income Area | +0.722 | Routes through lower-income areas have higher risk |
| Transit Dependence | -0.510 | Complex relationship; may reflect reporting patterns |
| Service Frequency | +0.470 | More frequent service correlates with higher risk |

### Data Summary

| Dataset | Records | Date Range |
|---------|---------|------------|
| 311 Complaints (filtered) | 26,260 | 2024-2026 |
| Transit Routes | 105 | Current |
| Transit Stops | 4,373 | Current |
| Census Tracts | 627 | 2020 |

---

## Conclusion

Our analysis demonstrates that transit infrastructure challenges in San Diego are not distributed equally. Routes serving transit-dependent communities experience more complaints, creating an equity concern that warrants attention in maintenance planning.

The dashboard and predictive model we developed provide tools for ongoing monitoring and decision support. However, these tools should complement rather than replace local knowledge and community input. The limitations of administrative data mean that quantitative analysis alone cannot capture the full picture of community needs.

We hope this analysis contributes to more equitable transit service in San Diego by helping planners direct resources where they can have the greatest positive impact.

---

*This report was prepared as an educational project exploring transit equity analysis methods.*
