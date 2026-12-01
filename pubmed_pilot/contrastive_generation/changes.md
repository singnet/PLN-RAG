# Paired changes on sealed source targets

Each block gives the verbatim source, original statement IDs and exact expressions. For removed or added errors, the other arm lists its nearest expression or an empty list. Excerpt changes refer to the stored witness set.

## PMID 35392499 · raw · T04 · lost

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: sai_ace_hr (HazardRatio sai adverse_cerebrovascular_event 2.92) (STV 1.0 1.0))`
- `(: sai_vs_nai (ComparedTo sai nai) (STV 1.0 1.0))`

**Examples**

- `(: sai_unadjusted_hr (HazardRatio (Association sai ace_recurrence) unadjusted_model (PointMass 2.92)) (STV 1.0 1.0))`


## PMID 35392499 · raw · T05 · lost

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: mai_ace_hr (HazardRatio mai adverse_cerebrovascular_event 4.44) (STV 1.0 1.0))`
- `(: mai_vs_nai (ComparedTo mai nai) (STV 1.0 1.0))`

**Examples**

- `(: mais_unadjusted_hr (HazardRatio (Association mais ace_recurrence) unadjusted_model (PointMass 4.44)) (STV 1.0 1.0))`


## PMID 35392499 · raw · initial-stage-overstatement-2.92 · unsupported addition

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: sai_ace_hr (HazardRatio sai adverse_cerebrovascular_event 2.92) (STV 1.0 1.0))`

**Examples**

- `(: sai_unadjusted_hr (HazardRatio (Association sai ace_recurrence) unadjusted_model (PointMass 2.92)) (STV 1.0 1.0))`
- `(: sai_unadjusted_ci (ConfidenceInterval (Association sai ace_recurrence) unadjusted_model (PointMass 1.41) (PointMass 6.05)) (STV 1.0 1.0))`
- `(: sai_unadjusted_p (PValue (Association sai ace_recurrence) unadjusted_model (PointMass 0.004)) (STV 1.0 1.0))`


## PMID 35392499 · raw · initial-stage-overstatement-4.44 · unsupported addition

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: mai_ace_hr (HazardRatio mai adverse_cerebrovascular_event 4.44) (STV 1.0 1.0))`

**Examples**

- `(: mais_unadjusted_hr (HazardRatio (Association mais ace_recurrence) unadjusted_model (PointMass 4.44)) (STV 1.0 1.0))`
- `(: mais_unadjusted_p (PValueLessThan (Association mais ace_recurrence) unadjusted_model (PointMass 0.001)) (STV 1.0 1.0))`
- `(: mais_unadjusted_ci (ConfidenceInterval (Association mais ace_recurrence) unadjusted_model (PointMass 2.10) (PointMass 9.41)) (STV 1.0 1.0))`


## PMID 35392499 · accepted · T04 · lost

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: sai_vs_nai (ComparedTo sai nai) (STV 1.0 1.0))`
- `(: sai_ace_hr (HazardRatio sai adverse_cerebrovascular_event 2.92) (STV 1.0 1.0))`

**Examples**

- `(: sai_unadjusted_hr (HazardRatio (Association sai ace_recurrence) unadjusted_model (PointMass 2.92)) (STV 1.0 1.0))`


## PMID 35392499 · accepted · T05 · lost

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: mai_ace_hr (HazardRatio mai adverse_cerebrovascular_event 4.44) (STV 1.0 1.0))`
- `(: mai_vs_nai (ComparedTo mai nai) (STV 1.0 1.0))`

**Examples**

- `(: mais_unadjusted_hr (HazardRatio (Association mais ace_recurrence) unadjusted_model (PointMass 4.44)) (STV 1.0 1.0))`


## PMID 35392499 · accepted · initial-stage-overstatement-2.92 · unsupported addition

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: sai_ace_hr (HazardRatio sai adverse_cerebrovascular_event 2.92) (STV 1.0 1.0))`

**Examples**

- `(: sai_unadjusted_hr (HazardRatio (Association sai ace_recurrence) unadjusted_model (PointMass 2.92)) (STV 1.0 1.0))`
- `(: sai_unadjusted_ci (ConfidenceInterval (Association sai ace_recurrence) unadjusted_model (PointMass 1.41) (PointMass 6.05)) (STV 1.0 1.0))`
- `(: sai_unadjusted_p (PValue (Association sai ace_recurrence) unadjusted_model (PointMass 0.004)) (STV 1.0 1.0))`


## PMID 35392499 · accepted · initial-stage-overstatement-4.44 · unsupported addition

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: mai_ace_hr (HazardRatio mai adverse_cerebrovascular_event 4.44) (STV 1.0 1.0))`

**Examples**

- `(: mais_unadjusted_hr (HazardRatio (Association mais ace_recurrence) unadjusted_model (PointMass 4.44)) (STV 1.0 1.0))`
- `(: mais_unadjusted_p (PValueLessThan (Association mais ace_recurrence) unadjusted_model (PointMass 0.001)) (STV 1.0 1.0))`
- `(: mais_unadjusted_ci (ConfidenceInterval (Association mais ace_recurrence) unadjusted_model (PointMass 2.10) (PointMass 9.41)) (STV 1.0 1.0))`


## PMID 35392499 · retrieved · T04 · lost

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: sai_ace_hr (HazardRatio sai adverse_cerebrovascular_event 2.92) (STV 1.0 1.0))`

Stored support: shared.

**Examples**

- `(: sai_unadjusted_hr (HazardRatio (Association sai ace_recurrence) unadjusted_model (PointMass 2.92)) (STV 1.0 1.0))`

Stored support: shared.


## PMID 35392499 · retrieved · T05 · lost

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: mai_ace_hr (HazardRatio mai adverse_cerebrovascular_event 4.44) (STV 1.0 1.0))`

Stored support: shared.

**Examples**

- `(: mais_unadjusted_hr (HazardRatio (Association mais ace_recurrence) unadjusted_model (PointMass 4.44)) (STV 1.0 1.0))`

Stored support: shared.


## PMID 35392499 · retrieved · initial-stage-overstatement-2.92 · unsupported addition

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: sai_ace_hr (HazardRatio sai adverse_cerebrovascular_event 2.92) (STV 1.0 1.0))`

**Examples**

- `(: sai_unadjusted_hr (HazardRatio (Association sai ace_recurrence) unadjusted_model (PointMass 2.92)) (STV 1.0 1.0))`
- `(: sai_unadjusted_ci (ConfidenceInterval (Association sai ace_recurrence) unadjusted_model (PointMass 1.41) (PointMass 6.05)) (STV 1.0 1.0))`
- `(: sai_unadjusted_p (PValue (Association sai ace_recurrence) unadjusted_model (PointMass 0.004)) (STV 1.0 1.0))`


## PMID 35392499 · retrieved · initial-stage-overstatement-4.44 · unsupported addition

> Compared to the NAI cohort, patients with SAI (HR, 2.92; 95% CI, 1.41-6.05; p = 0.004) and MAIs (HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.

> In analysis adjusted for age and surgery modalities, the corresponding HR was 2.90 (95% CI: 1.41-5.98) for SAI and 4.10 (95% CI: 1.95-8.63) for MAIs, and this effect remained persistent on further adjustment for several potential confounders.

**Baseline**

- `(: mai_ace_hr (HazardRatio mai adverse_cerebrovascular_event 4.44) (STV 1.0 1.0))`

**Examples**

- `(: mais_unadjusted_hr (HazardRatio (Association mais ace_recurrence) unadjusted_model (PointMass 4.44)) (STV 1.0 1.0))`
- `(: mais_unadjusted_p (PValueLessThan (Association mais ace_recurrence) unadjusted_model (PointMass 0.001)) (STV 1.0 1.0))`
- `(: mais_unadjusted_ci (ConfidenceInterval (Association mais ace_recurrence) unadjusted_model (PointMass 2.10) (PointMass 9.41)) (STV 1.0 1.0))`


## PMID 38697154 · raw · cancer-site-matching · unsupported removed

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: m1_adj_cancer_site (AdjustedFor cox_model_matching_adjusted cancer_site) (STV 1.0 1.0))`

**Examples**

- `(: mv_cancer_site (MatchingVariable study cancer_site) (STV 1.0 1.0))`


## PMID 38697154 · raw · cancer-site-stratified · unsupported removed

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: m2_adj_cancer_site (AdjustedFor cox_model_stratified_adjusted cancer_site) (STV 1.0 1.0))`

**Examples**

- `(: mv_cancer_site (MatchingVariable study cancer_site) (STV 1.0 1.0))`


## PMID 38697154 · raw · curative-treatment-as-covariate · unsupported addition

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: cox_stratification (StratifiedBy cox_proportional_hazards_model curative_intent_treatment_receipt) (STV 1.0 1.0))`
- `(: m2_strat_treatment (StratifiedBy cox_model_stratified_adjusted curative_intent_treatment_receipt) (STV 1.0 1.0))`

**Examples**

- `(: adj_curative_treatment (AdjustedFor cox_proportional_hazard_model receipt_of_curative_treatment) (STV 1.0 1.0))`


## PMID 38697154 · accepted · cancer-site-matching · unsupported removed

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: m1_adj_cancer_site (AdjustedFor cox_model_matching_adjusted cancer_site) (STV 1.0 1.0))`

**Examples**

- `(: mv_cancer_site (MatchingVariable study cancer_site) (STV 1.0 1.0))`


## PMID 38697154 · accepted · cancer-site-stratified · unsupported removed

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: m2_adj_cancer_site (AdjustedFor cox_model_stratified_adjusted cancer_site) (STV 1.0 1.0))`

**Examples**

- `(: mv_cancer_site (MatchingVariable study cancer_site) (STV 1.0 1.0))`


## PMID 38697154 · accepted · curative-treatment-as-covariate · unsupported addition

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: cox_stratification (StratifiedBy cox_proportional_hazard_model curative_intent_treatment_receipt) (STV 1.0 1.0))`
- `(: m2_strat_treatment (StratifiedBy cox_model_stratified_adjusted curative_intent_treatment_receipt) (STV 1.0 1.0))`

**Examples**

- `(: adj_curative_treatment (AdjustedFor cox_proportional_hazard_model receipt_of_curative_treatment) (STV 1.0 1.0))`


## PMID 38697154 · retrieved · T06 · excerpt missing → shared

> Matching was done in a 1:5 ratio according to 5-year age group, gender, diagnosis year, cancer site, and disease stage.

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

**Baseline**

- `(: m1_adj_age_group (AdjustedFor cox_model_matching_adjusted five_year_age_group) (STV 1.0 1.0))`
- `(: matching_var_age_group (MatchingVariable matching five_year_age_group) (STV 1.0 1.0))`

Stored support: missing.

**Examples**

- `(: cox_adj_age (AdjustedFor cox_proportional_hazard_model five_year_age_group) (STV 1.0 1.0))`

Stored support: shared.


## PMID 38697154 · retrieved · T07 · excerpt missing → shared

> Matching was done in a 1:5 ratio according to 5-year age group, gender, diagnosis year, cancer site, and disease stage.

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

**Baseline**

- `(: m1_adj_gender (AdjustedFor cox_model_matching_adjusted gender) (STV 1.0 1.0))`
- `(: matching_var_gender (MatchingVariable matching gender) (STV 1.0 1.0))`

Stored support: missing.

**Examples**

- `(: cox_adj_gender (AdjustedFor cox_proportional_hazard_model gender) (STV 1.0 1.0))`

Stored support: shared.


## PMID 38697154 · retrieved · T08 · excerpt missing → shared

> Matching was done in a 1:5 ratio according to 5-year age group, gender, diagnosis year, cancer site, and disease stage.

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

**Baseline**

- `(: m1_adj_diagnosis_year (AdjustedFor cox_model_matching_adjusted diagnosis_year) (STV 1.0 1.0))`
- `(: matching_var_diagnosis_year (MatchingVariable matching diagnosis_year) (STV 1.0 1.0))`

Stored support: missing.

**Examples**

- `(: cox_adj_diag_year (AdjustedFor cox_proportional_hazard_model diagnosis_year) (STV 1.0 1.0))`

Stored support: shared.


## PMID 38697154 · retrieved · T09 · excerpt missing → shared

> Matching was done in a 1:5 ratio according to 5-year age group, gender, diagnosis year, cancer site, and disease stage.

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

**Baseline**

- `(: m1_adj_disease_stage (AdjustedFor cox_model_matching_adjusted disease_stage) (STV 1.0 1.0))`
- `(: matching_var_disease_stage (MatchingVariable matching disease_stage) (STV 1.0 1.0))`

Stored support: missing.

**Examples**

- `(: cox_adj_stage (AdjustedFor cox_proportional_hazard_model disease_stage) (STV 1.0 1.0))`

Stored support: shared.


## PMID 38697154 · retrieved · cancer-site-matching · unsupported removed

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: m1_adj_cancer_site (AdjustedFor cox_model_matching_adjusted cancer_site) (STV 1.0 1.0))`

**Examples**

- `(: mv_cancer_site (MatchingVariable study cancer_site) (STV 1.0 1.0))`


## PMID 38697154 · retrieved · cancer-site-stratified · unsupported removed

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: m2_adj_cancer_site (AdjustedFor cox_model_stratified_adjusted cancer_site) (STV 1.0 1.0))`

**Examples**

- `(: mv_cancer_site (MatchingVariable study cancer_site) (STV 1.0 1.0))`


## PMID 38697154 · retrieved · curative-treatment-as-covariate · unsupported addition

> the receipt of treatment with curative intent (2012-17 matched cohort), using logistic regression adjusted for matching variables (excluding cancer site) and route to diagnosis; and overall survival following cancer diagnosis (2012-17 matched cohort), using a Cox proportional hazards model adjusted for matching variables (excluding cancer site) and route to diagnosis, with stratification for the receipt of any treatment with curative intent.

> Being diagnosed in prison was associated with a significantly increased risk of death on adjustment for matching variables (347 deaths during 2021·9 person-years in the prison cohort vs 1626 deaths during 10 944·2 person-years in the general population; adjusted HR 1·16 [95% CI 1·03-1·30]); this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).

**Baseline**

- `(: cox_stratification (StratifiedBy cox_proportional_hazard_model curative_intent_treatment_receipt) (STV 1.0 1.0))`
- `(: m2_strat_treatment (StratifiedBy cox_model_stratified_adjusted curative_intent_treatment_receipt) (STV 1.0 1.0))`

**Examples**

- `(: adj_curative_treatment (AdjustedFor cox_proportional_hazard_model receipt_of_curative_treatment) (STV 1.0 1.0))`


## PMID 40759939 · raw · T01 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_age (AdjustedFor regression_analysis age) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

**Examples**

- `(: adj_age (AdjustedFor regression_analysis age) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`


## PMID 40759939 · raw · T02 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_sex (AdjustedFor regression_analysis sex) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

**Examples**

- `(: adj_sex (AdjustedFor regression_analysis sex) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`


## PMID 40759939 · raw · T03 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_time_since_death (AdjustedFor regression_analysis time_since_death) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

**Examples**

- `(: adj_time_since_death (AdjustedFor regression_analysis time_since_death) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`


## PMID 40759939 · accepted · T01 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_age (AdjustedFor regression_analysis age) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

**Examples**

- `(: adj_age (AdjustedFor regression_analysis age) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`


## PMID 40759939 · accepted · T02 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_sex (AdjustedFor regression_analysis sex) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

**Examples**

- `(: adj_sex (AdjustedFor regression_analysis sex) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`


## PMID 40759939 · accepted · T03 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_time_since_death (AdjustedFor regression_analysis time_since_death) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

**Examples**

- `(: adj_time_since_death (AdjustedFor regression_analysis time_since_death) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`


## PMID 40759939 · retrieved · T01 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_age (AdjustedFor regression_analysis age) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

Stored support: direct.

**Examples**

- `(: adj_age (AdjustedFor regression_analysis age) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`

Stored support: direct.


## PMID 40759939 · retrieved · T02 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_sex (AdjustedFor regression_analysis sex) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

Stored support: direct.

**Examples**

- `(: adj_sex (AdjustedFor regression_analysis sex) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`

Stored support: direct.


## PMID 40759939 · retrieved · T03 · recovered

> Regression analysis (linear and logistic) was used to identify factors associated with resilience, and the association of resilience with psychological distress and prolonged grief disorder (adjusted for age, sex, and time since death).

**Baseline**

- `(: adjusted_time_since_death (AdjustedFor regression_analysis time_since_death) (STV 1.0 1.0))`
- `(: linear_regression_used (UsedMethod this_study linear_regression) (STV 1.0 1.0))`
- `(: logistic_regression_used (UsedMethod this_study logistic_regression) (STV 1.0 1.0))`

Stored support: direct.

**Examples**

- `(: adj_time_since_death (AdjustedFor regression_analysis time_since_death) (STV 1.0 1.0))`
- `(: regression_kind_linear (IsA regression_analysis linear_regression) (STV 1.0 1.0))`
- `(: regression_kind_logistic (IsA regression_analysis logistic_regression) (STV 1.0 1.0))`
- `(: regression_assoc_distress (InvestigatedAssociation regression_analysis resilience psychological_distress) (STV 1.0 1.0))`
- `(: regression_assoc_grief (InvestigatedAssociation regression_analysis resilience prolonged_grief_disorder) (STV 1.0 1.0))`

Stored support: direct.


## PMID 41308281 · retrieved · T01 · excerpt direct → shared

> Linear mixed-effects models were employed to estimate acute changes at the time of HL onset and the annual rate of change in depressive symptoms post-HL, while adjusting for pre-HL trajectories and baseline covariates.

**Baseline**

- `(: model_adj1 (AdjustedFor linear_mixed_effect_model pre_hl_trajectory) (STV 1.0 1.0))`

Stored support: direct.

**Examples**

- `(: lmm_adjust_pre_hl (AdjustedFor linear_mixed_effect_model pre_hl_depressive_trajectory) (STV 1.0 1.0))`

Stored support: shared.

