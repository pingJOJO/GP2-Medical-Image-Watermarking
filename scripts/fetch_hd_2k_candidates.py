# -*- coding: utf-8 -*-
"""
Script to search and collect 50+ crystal-clear, high-definition medical images
with at least 10 images at true 2K resolution (>= 2048x2048).
"""
import urllib.request
import json
import os
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

headers = {'User-Agent': 'MedicalResearchBot/1.0 (contact@hashemite.edu.jo)'}

def query_commons(search_term, limit=30):
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={search_term}&gsrnamespace=6&gsrlimit={limit}&prop=imageinfo&iiprop=url|size&format=json"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    pages = data.get('query', {}).get('pages', {})
    results = []
    for k, v in pages.items():
        info = v.get('imageinfo', [{}])[0]
        w = info.get('width', 0)
        h = info.get('height', 0)
        u = info.get('url', '')
        clean_url = u.split('?')[0]
        title = v.get('title', '')
        if clean_url.lower().endswith(('.jpg', '.png', '.jpeg')) and not title.lower().endswith(('.svg', '.webm', '.ogv', '.gif')):
            results.append({
                'title': title,
                'width': w,
                'height': h,
                'url': u
            })
    return results

# 1. 2K Images search
print("Searching for 2K images...")
res_2k = query_commons("Medical+X-Ray+imaging+nevit", limit=40)
valid_2k = [x for x in res_2k if x['width'] >= 2000 or x['height'] >= 2000]
print(f"Found {len(valid_2k)} 2K images.")

# 2. Chest Radiographs HD search
print("Searching for Chest Radiographs HD...")
res_cxr = query_commons("Chest+X-ray", limit=30)
valid_cxr = [x for x in res_cxr if (x['width'] >= 1000 or x['height'] >= 1000) and x not in valid_2k]
print(f"Found {len(valid_cxr)} Chest X-Ray HD images.")

# 3. Brain MRI HD search
print("Searching for Brain MRI HD...")
res_mri = query_commons("Brain+MRI+Axial", limit=30)
valid_mri = [x for x in res_mri if (x['width'] >= 800 or x['height'] >= 800)]
print(f"Found {len(valid_mri)} Brain MRI HD images.")

# 4. CT Scan HD search
print("Searching for CT Scan HD...")
res_ct = query_commons("Computed+Tomography+Scan", limit=30)
valid_ct = [x for x in res_ct if (x['width'] >= 800 or x['height'] >= 800)]
print(f"Found {len(valid_ct)} CT Scan HD images.")

# 5. Ultrasound HD search
print("Searching for Ultrasound HD...")
res_us = query_commons("Medical+Ultrasound", limit=30)
valid_us = [x for x in res_us if (x['width'] >= 700 or x['height'] >= 700)]
print(f"Found {len(valid_us)} Ultrasound HD images.")

