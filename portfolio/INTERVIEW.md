# Project defense guide

Answer in your own words. Reproduce examples before presenting.

## Research motivation

1. **What does AIHPRA do?** It checks security claims against recorded HTTP observations and compares releases using comparable evidence.
2. **What does the name stand for?** The reviewed documentation calls it AIHPRA Security Assurance Studio. Do not invent an expansion.
3. **Why can a missing route be misleading?** A missing response cannot show that the original control is now configured correctly.
4. **What is a scoped claim?** A statement tied to a particular context and capture, such as a control on one response.
5. **How is guidance different from observation?** Guidance describes a desired control. An observation records what was measured.
6. **What is the research question?** Whether adaptive selection reduces decision loss compared with a trained static order under a source budget.
7. **Why is a static baseline important?** A policy can seem effective against an arbitrary order while losing to a source order selected on training data.
8. **What is original here?** The project operationalizes scoped review with a budget and evaluates it reproducibly. Priority over prior research has not been established.
9. **What did the experiment find?** The trained static order had lower loss and higher coverage on the primary synthetic test.
10. **Why report a negative result?** It constrains claims and identifies where added complexity has not demonstrated value.

## Algorithms and mathematics

11. **What are the possible source outcomes?** Agreement, contradiction and unusable evidence.
12. **When is evidence unusable?** When its kind, scope, capture, completeness or value fails the contract.
13. **What is the target label?** Whether the Boolean claim matches the generated latent property.
14. **How is support probability estimated?** Add one positive count and one negative count to matching training histories, then divide positives by the total.
15. **Why smooth the estimate?** It avoids extreme estimates in small cells. It does not guarantee calibration.
16. **What is the budget?** The maximum sum of assumed costs for queried sources.
17. **How does the policy choose an action?** It compares estimated loss for stopping and querying with the remaining budget.
18. **Why can it abstain?** It may lack usable evidence, encounter conflict or estimate that stopping has lower loss.
19. **What is the loss?** Twelve per wrong decision, one per abstention and 0.035 per cost unit.
20. **What changes if error cost increases?** A policy can favor abstention or additional evidence. The effect depends on the data and budget.

## Architecture and engineering

21. **Where does the experiment run?** In the offline Python module and experiment runner, separate from the live studio assessment path.
22. **Why keep a read-only dashboard?** It presents frozen results without collecting new data or fitting a model in the browser.
23. **What does the Flask route return?** Committed aggregate results and selected synthetic example traces.
24. **Why use SQLite in the studio?** It supports local persistence with a small deployment footprint. Concurrency and scale need separate evaluation.
25. **Why use containers?** They package dependencies and define runtime boundaries for reproducible local startup.
26. **What does a non-root container provide?** It limits privileges available to the application process.
27. **Why separate generation from evaluation?** It makes assumptions, splits and results easier to inspect and reproduce.
28. **What does the health check establish?** The application responds at its health endpoint. It does not prove every feature works.
29. **What is a regression test here?** A test that preserves behavior such as rejecting stale observations or honoring a zero budget.
30. **How would you reproduce the table?** Run the experiment module and compare its JSON with the frozen artifact.

## Security and machine learning

31. **Why is a matching scope insufficient by itself?** A well-scoped source can still contain an incorrect value.
32. **Why can two sources agree and still be wrong?** Their failures may be correlated.
33. **What is least privilege in deployment?** Give the process only the permissions needed for its task.
34. **What is provenance?** Information about the origin and context of an observation.
35. **What is calibration?** Predictions near a stated probability should be correct at approximately that frequency in the relevant population.
36. **What is Brier score?** The mean squared difference between a probability score and the binary target.
37. **What is expected calibration error?** A weighted average of the gaps between scores and observed frequencies in bins.
38. **What does ROC-AUC measure?** How often a positive example ranks above a negative one, with ties receiving partial credit.
39. **Why report precision and recall?** Precision describes supported predictions that are correct. Recall measures the fraction of true support cases found.
40. **What is the no-regime ablation?** It removes regime conditioning from the adaptive policy to test the value of that information.

## Evaluation and limitations

41. **Why group by family?** Closely related cases should not appear in both training and testing.
42. **What leakage remains?** All families share the same synthetic generator and assumptions.
43. **How many test families are there?** Five, containing 200 cases.
44. **Why bootstrap families?** Resampling individual cases would ignore within-family dependence.
45. **What does the interval show?** It describes resampling uncertainty for the observed families under the specified protocol.
46. **Why is full consensus not budget-matched?** It queries all four sources at cost seven, above the default budget of five.
47. **How are abstentions counted?** They are reported separately in the matrix and count as missed support in recall.
48. **What does repeated splitting establish?** Sensitivity to split assignment within the same dataset. It does not create independent replications.
49. **Why can coverage decline with a larger budget?** The policy can choose a different sequence or stop differently when its decision horizon changes.
50. **What would justify a stronger claim?** Independently labeled authorized cases, a preregistered protocol and a fresh external test cohort.

## Research defense

51. **What is a confounder here?** Assumed source costs may favor one policy. Measure actual review time in a future study.
52. **What was the weakest assumption?** Source reliability and dependence were designed by the generator.
53. **What would you change first?** Collect independent labels and assess reviewer agreement before tuning on more synthetic cases.
54. **What did AI assistance contribute?** The repository records assistance in code, evaluation and writing. Identify your own verified decisions and tests.
55. **What should you study personally?** Conditional probability, expected loss, calibration, grouped evaluation, HTTP security controls and the application's data flow.
