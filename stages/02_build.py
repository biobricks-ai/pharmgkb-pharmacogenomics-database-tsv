import pandas as pd
import zipfile
import io
import os
import re

def main():
    os.makedirs("brick", exist_ok=True)
    
    # 1. Load Chemicals
    print("Loading chemicals...")
    chem_df = None
    try:
        with zipfile.ZipFile("download/chemicals.zip") as z:
            fname = [n for n in z.namelist() if n.endswith("chemicals.tsv")][0]
            with z.open(fname) as f:
                chem_df = pd.read_csv(f, sep="\t", dtype=str)
    except Exception as e:
        print(f"Error loading chemicals: {e}")
        exit(1)

    chem_df.columns = [c.strip() for c in chem_df.columns]
    
    # Find columns
    smiles_col = None
    for c in chem_df.columns:
        if "smiles" in c.lower():
            smiles_col = c
            break
            
    id_col = "PharmGKB Accession Id"
    if id_col not in chem_df.columns:
        if "Accession Id" in chem_df.columns:
            id_col = "Accession Id"
        else:
            print("Failed to identify ID column in chemicals")
            exit(1)
            
    name_col = "Name"
    if name_col not in chem_df.columns:
        print("Failed to identify Name column in chemicals")
        exit(1)

    if not smiles_col:
        print("No SMILES column found. Cannot build brick with structures.")
        # We can still proceed without smiles? The prompt asks for it.
        # But for now let's assume we need it.
        # Check if we can proceed.
        # Actually, let's just proceed with empty smiles if needed?
        # But the point is structure.
        # Let's fail if strictly required. But I'll try to continue.
        pass

    # Build name map: lower_name -> (id, smiles)
    name_map = {}
    count_smiles = 0
    
    for idx, row in chem_df.iterrows():
        nid = row[id_col]
        name = str(row[name_col]).strip().lower()
        smiles = row[smiles_col] if smiles_col and not pd.isna(row[smiles_col]) else None
        
        if smiles:
            count_smiles += 1
            
        entry = {'id': nid, 'smiles': smiles}
        name_map[name] = entry
        
        # Also handle Generic Names if present?
        # "Generic Names" might be comma separated? "warfarin, coumadin"
        if "Generic Names" in chem_df.columns and not pd.isna(row["Generic Names"]):
            generics = re.split(r'[",;]+', str(row["Generic Names"]))
            for g in generics:
                g = g.strip().lower()
                if g and g not in name_map:
                    name_map[g] = entry

    print(f"Loaded chemicals. {len(name_map)} names mapped. {count_smiles} have SMILES.")

    # 2. Load Clinical Annotations
    print("Loading clinical annotations...")
    ann_df = None
    try:
        with zipfile.ZipFile("download/clinicalAnnotations.zip") as z:
            fname = [n for n in z.namelist() if n.endswith("clinical_annotations.tsv")][0]
            with z.open(fname) as f:
                ann_df = pd.read_csv(f, sep="\t", dtype=str)
    except Exception as e:
        print(f"Error loading clinical annotations: {e}")
        exit(1)

    ann_df.columns = [c.strip() for c in ann_df.columns]
    
    # Drug column
    drug_col = "Drug(s)"
    if drug_col not in ann_df.columns:
        print(f"Column '{drug_col}' not found. Available: {ann_df.columns}")
        exit(1)

    # 3. Join
    print("Joining annotations with chemicals...")
    expanded_rows = []
    
    matched_count = 0
    unmatched_drugs = set()
    
    for idx, row in ann_df.iterrows():
        drugs_str = row[drug_col]
        if pd.isna(drugs_str):
            continue
            
        drugs = re.split(r'[;]+', str(drugs_str))
        
        found_match = False
        for d in drugs:
            d_clean = d.strip().lower()
            if d_clean in name_map:
                chem_info = name_map[d_clean]
                if chem_info['smiles']: # Only keep if SMILES exists? Or keep anyway?
                    # Let's keep if we have ID, SMILES is optional but preferred
                    new_row = row.to_dict()
                    new_row['chemical_id'] = chem_info['id']
                    new_row['smiles'] = chem_info['smiles']
                    new_row['matched_drug_name'] = d.strip()
                    expanded_rows.append(new_row)
                    matched_count += 1
                    found_match = True
            else:
                unmatched_drugs.add(d_clean)
        
    print(f"Matched {matched_count} annotation-drug pairs.")
    print(f"Unmatched drug names sample: {list(unmatched_drugs)[:10]}")

    if not expanded_rows:
        print("No matches found.")
        # If no matches, we might need to adjust matching strategy.
        exit(1)

    result_df = pd.DataFrame(expanded_rows)
    
    # Select columns to clean up
    # Ensure columns from schema are present
    # smiles, chemical_id, Clinical Annotation ID, Level of Evidence, Score, Phenotype(s), Gene
    # Rename if necessary
    
    # Save
    out_path = "brick/data.parquet"
    result_df.to_parquet(out_path, index=False)
    print(f"Saved to {out_path}")

if __name__ == "__main__":
    main()
