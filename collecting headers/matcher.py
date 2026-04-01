import os
import json
import difflib

def get_headers(filepath):
    headers = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            stripped = line.strip()
            if stripped.startswith('#'):
                headers.append((idx, stripped))
    return headers

def get_norm(s):
    return ''.join(c.lower() for c in s if c.isalnum())

def align_headers(clean_headers, unclean_headers):
    N = len(clean_headers)
    M = len(unclean_headers)
    
    dp = [[(0, 0, 0)] * (M + 1) for _ in range(N + 1)]
    
    norm_c = [get_norm(h) for _, h in clean_headers]
    norm_u = [get_norm(h) for _, h in unclean_headers]
    
    for i in range(1, N + 1):
        for j in range(1, M + 1):
            nc = norm_c[i-1]
            nu = norm_u[j-1]
            
            is_match = False
            if len(nc) > 0:
                if nu.startswith(nc) or nc == nu:
                    is_match = True
                elif len(nc) >= 5 and len(nu) >= len(nc):
                    ratio = difflib.SequenceMatcher(None, nc, nu[:len(nc)]).ratio()
                    if ratio > 0.85:
                        is_match = True
            
            if is_match:
                best_len = dp[i-1][j-1][0] + 1
                dp[i][j] = (best_len, i-1, j-1)
            else:
                top = dp[i-1][j][0]
                left = dp[i][j-1][0]
                if top >= left:
                    dp[i][j] = (top, i-1, j)
                else:
                    dp[i][j] = (left, i, j-1)
                    
    i, j = N, M
    matches = []
    while i > 0 and j > 0:
        val, pi, pj = dp[i][j]
        if pi == i - 1 and pj == j - 1 and dp[pi][pj][0] == val - 1:
            matches.append((i-1, j-1))
        i, j = pi, pj
            
    matches.reverse()
    return matches

def extract_paragraph(c_text, u_text):
    c_idx = 0
    u_idx = 0
    
    def is_ignorable(char):
        return char in [' ', '*', '_', '#', '\u200b']
        
    while c_idx < len(c_text) and u_idx < len(u_text):
        if is_ignorable(c_text[c_idx]):
            c_idx += 1
            continue
        if is_ignorable(u_text[u_idx]):
            u_idx += 1
            continue
            
        if c_text[c_idx].lower() == u_text[u_idx].lower():
            c_idx += 1
            u_idx += 1
        else:
            c_idx += 1
            u_idx += 1

    while u_idx < len(u_text) and is_ignorable(u_text[u_idx]):
        u_idx += 1
        
    return u_text[u_idx:].strip()

cleaned_dir = 'cleanned'
uncleaned_dir = 'output'
output_json = 'headers_dataset.json'

dataset = []

for filename in os.listdir(cleaned_dir):
    if not filename.endswith('.md'):
        continue
        
    clean_path = os.path.join(cleaned_dir, filename)
    unclean_path = os.path.join(uncleaned_dir, filename)
    
    if not os.path.exists(unclean_path):
        continue
        
    clean_headers = get_headers(clean_path)
    unclean_headers = get_headers(unclean_path)
    
    matches_indices = align_headers(clean_headers, unclean_headers)
    
    for c_idx, u_idx in matches_indices:
        c_text = clean_headers[c_idx][1]
        u_text = unclean_headers[u_idx][1]
        
        paragraph_part = extract_paragraph(c_text, u_text)
        
        if paragraph_part and len(paragraph_part) > 2: # Ignore cases that just have a loose char trailing 
            corrected_text = f"{c_text}\n{paragraph_part}"
            
            dataset.append({
                "cleanned": corrected_text,
                "not cleanned": u_text,
                "filename": filename
            })

print(f"Total pairs found: {len(dataset)}")

with open(output_json, 'w', encoding='utf-8') as f:
    json.dump(dataset, f, ensure_ascii=False, indent=2)
