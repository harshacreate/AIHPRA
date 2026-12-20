# Labeling and generation guidelines

The generator samples a latent Boolean property and a Boolean claim. Equality defines support and inequality defines refutation. The generator adds controlled source unavailability, context mismatch, incompleteness and value errors. Some source errors and outages share a random event.

A source is usable only when its kind is observation, its scope and capture match the case, its completeness flag is true and its recorded value is Boolean. A usable record agrees with the claim or contradicts it. Other records are unusable. A usable record can still be wrong relative to the latent truth.

These labels are generated, not adjudicated by experts. A real study would require an annotation guide, independent reviewers, disagreement resolution and a fresh held-out evaluation.
