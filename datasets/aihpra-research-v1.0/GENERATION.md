# Generation procedure

The standard-library generator creates 30 families with 40 cases each. It rotates three regimes and uses a family-specific pseudorandom stream derived from the master seed. Availability varies by regime and source. The code records all rates and the exact random sampling order.

The splitter shuffles family identifiers with seed 17 and assigns 20 families to training, five to validation and five to testing. Generated identifiers are synthetic. Run the generator into a new directory to compare output without overwriting the frozen files.

    python3 -m scripts.generate_evidence_budget /tmp/aihpra-generated
    python3 -m scripts.validate_evidence_budget --data /tmp/aihpra-generated --output /tmp/aihpra-quality.json

The validation script checks exact regeneration, labels, source keys and family separation. See quality.json for the frozen summary and hashes.
