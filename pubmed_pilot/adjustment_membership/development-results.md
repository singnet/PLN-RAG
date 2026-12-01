# Development evidence

## Historical trace

In PMID 39227021, batch 3 contains “We adjusted for significant covariates as assessed in baseline characteristics.” Two input units later it says “Groups were different in baseline characteristics including age, race/ethnicity, parity, BMI, insurance status, comorbidity risk, and attendance at postpartum exam.” This establishes differences between groups. It does not identify which variables entered the adjustment. No document naming cue was present. The local hint included “one fact per listed covariate.” Kimi's raw response already contained seven study-level AdjustedFor atoms. All seven were accepted and became frames F3.1–F3.7, each with a null sentence excerpt. The first change of meaning is in generation. The source cannot establish that the hint alone caused that particular draw.

In PMID 39423936, batch 1 says “the covariates were age, ethnicity, Townsend deprivation index, physical activity, multimorbidity count, total energy intake, body fat percentage and the month of assessment.” This licenses a study covariate roster. It gives no adjustment owner or adjustment operation. Raw generation instead emitted eight paper-wide adjustment assertions. The age assertion became F1.20. Its stored sentence is the roster. Batch 2 says “Model 1 was unadjusted; model 2 adjusted for age, ethnicity, deprivation index and month of assessment”. It explicitly supports F2.13, the model-2 age assertion. The two sentences answer different questions about the same variable. Neither batch received the document-level cue. The revised development run emitted the roster as Covariate facts and retained the model-2 age adjustment. The later named models explicitly inherit model 2's adjustment by the paper’s descriptions.

The trace contains the unabridged source units, recorded prepared context, raw PLN response statements, accepted atoms, frames and original stored excerpts. The complete DSPy ChatAdapter messages were rendered offline from the historical capture, frozen program, demonstrations and verified PLN specification. Provider-side wire messages were not archived. [Historical trace](development-trace.json)

## Paired synthetic controls

The score is exact owner and set with no additional adjustment assertion. Each control was ingested independently with the frozen and revised opt-in hints.

| Source, verbatim | Frozen | Revised |
|---|---|---|
| The primary model adjusted for age and smoking. Age and smoking differed between groups. | Both members, primary model | Both members, primary model |
| The primary model adjusted for significant baseline covariates. Age and smoking differed between groups. | Two unsupported individual refinements; class omitted | Qualified class only |
| Age and smoking differed between groups. Both variables entered the primary model as adjustment covariates. | Both members, primary model | Both members, primary model |
| Model 1 adjusted for age. Model 2 adjusted for age and smoking. | Age on both, smoking only on model 2 | Age on both, smoking only on model 2 |
| Model 1 adjusted for age and smoking. Model 2 adjusted for age. | Smoking only on model 1 | Smoking only on model 1 |

## Previously inspected scope gains

The revised draw retained the three earlier gains. The source describes “Analyses were adjusted for age, sex, ethnicity and area-level deprivation” in PMID 36670541 and later explicitly contrasts unadjusted and adjusted analyses. Age stayed on `adjusted_analysis`. PMID 38219085 describes “linear regression models that were unadjusted and adjusted for maternal age and body mass index (BMI)”. Maternal age stayed on the adjusted linear regression model. PMID 37932789 specifies “model 1 (adjustment of BMI) and in model 2(adjustment of BMI, smoking, drinking, hypertension and leukocyte)”. Smoking stayed on model 2.

## Original class regression after revision

PMID 39227021 **failed on the whole abstract**. The revised hint was present in batch 3’s recorded generation context. The raw response again named the same seven individual variables, all seven reached persistent frames, none had a supporting excerpt, and no frame preserved the qualified class. In the synthetic minimal pair, the same hint produced the qualified class and zero individual refinements. A success on the simplified wording therefore did not repair the observed regression. [Both arms' raw generations and persisted development records](development-evidence.json)

On the two positive gains from the previous fresh comparison, the revised hint retained both analysis owners and both citations. PMID 35670958 reports “Model 1 adjusted for gender and age and Model 2 adjusted for gender, age and BMI.” The revised frame F2.22 assigns BMI to model 2. PMID 37943555 says that “logistic regression analyses were used to examine the association of baseline and change in life space with change in cognition unadjusted and adjusted for demographics, cardiovascular risk factors, depression, gait speed, and physical activity.” The revised F1.19 assigns demographics to the adjusted analysis; the distinct mixed-effects model did not acquire a demographic adjustment. [Previous scope regression captures](scope-regressions.json)

PMID 37744485 was an additional inspected check on model identity. The revised run kept age on the age-only regression and also on the separately documented age-plus-comorbidity regression. As with the parent opt-in hint, neither age frame had a stored excerpt. The comorbidity frame cited the later model correctly.
