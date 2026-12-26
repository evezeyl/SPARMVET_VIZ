Example data of the recipe 1_test_data_ST22_dummy (testing/recipes/1_test_data_ST22_dummy.data.yaml lists the files).

The data are invented. They are made by assets/scripts/generate_demo_data.py from a fixed seed, and they show what the app can
do: what the figures show are not findings. Real database entries (genes, accessions, sequence types, serotypes) and their
sources and licences: assets/demo_reference/README.md. The groupings of genes, plasmids and sequence types are assumptions,
except where a publication is cited there.

To make the files again (same seed, same bytes):
    ./.venv/bin/python assets/scripts/generate_demo_data.py --out testing/data/1_test_data_ST22_dummy --overwrite
The folder Virulence_genes_APEC (the list of 11 virulence genes) is not made by the script.

Removed (2026-12-24): test_data_Detailed_Summary_*.tsv, no recipe read it. This note expires 2026-12-31.
