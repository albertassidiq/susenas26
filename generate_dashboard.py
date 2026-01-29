import os
import re
import json
import pandas as pd

# Configuration
LOG_DIR = r'c:\Users\Axioo Pongo\Documents\Kerja\2026\SUSENAS\MAR\72'
ALOKASI_FILE = os.path.join(LOG_DIR, 'alokasi.xlsx')
OUTPUT_FILE = os.path.join(LOG_DIR, 'visualisasi_log.html')

EDU_MAP = {
    '1': '< SMP',
    '2': 'SMP',
    '3': 'SMA',
    '4': '> SMA'
}

def load_staff_data(path):
    try:
        df = pd.read_excel(path)
        # Ensure NKS is string for matching
        df['NKS'] = df['NKS'].astype(str)
        # Create a dictionary for quick lookup: {nks: {'ppl': ..., 'pml': ...}}
        staff_map = {}
        for _, row in df.iterrows():
            staff_map[row['NKS']] = {
                'ppl': row['PPL'],
                'pml': row['PML']
            }
        return staff_map
    except Exception as e:
        print(f"Error reading alokasi.xlsx: {e}")
        return {}

def parse_logs(path, staff_map):
    data = []
    if not os.path.exists(path):
        return data
        
    files = [f for f in os.listdir(path) if f.endswith('.log')]
    
    for filename in files:
        # Extract NKS from filename (first 5 digits)
        nks_match = re.match(r'^(\d+)', filename)
        nks = nks_match.group(1) if nks_match else 'Unknown'
        
        # Get staff info
        staff_info = staff_map.get(nks, {'ppl': '-', 'pml': '-'})
        
        filepath = os.path.join(path, filename)
        with open(filepath, 'r') as f:
            for line in f:
                if not line.strip(): continue
                parts = line.split(';')
                if len(parts) < 6: continue
                
                # Parse main part
                main_part = parts[0].strip()
                nus_match = re.search(r'Urutan NUS (.*?) Nomor Ruta (\d+)', main_part)
                
                if nus_match:
                    nama = nus_match.group(1).strip()
                    ruta = nus_match.group(2).strip()
                else:
                    nama = "Unknown"
                    ruta = "-"
                
                sls = parts[1].split('=')[1].strip() if '=' in parts[1] else ''
                kk = parts[2].split('=')[1].strip() if '=' in parts[2] else ''
                bangunan = parts[3].split('=')[1].strip() if '=' in parts[3] else ''
                alamat = parts[4].split('=')[1].strip() if '=' in parts[4] else ''
                pend_code = parts[5].split('=')[1].strip() if '=' in parts[5] else ''
                
                # Map education code to label
                pend_label = EDU_MAP.get(pend_code, pend_code)
                
                data.append({
                    'nks': nks,
                    'sumber': filename,
                    'nama': nama,
                    'ruta': ruta,
                    'sls': sls,
                    'kk': kk,
                    'bangunan': bangunan,
                    'alamat': alamat,
                    'pendidikan_code': pend_code,
                    'pendidikan': pend_label,
                    'ppl': staff_info['ppl'],
                    'pml': staff_info['pml']
                })
    return data

def generate_html(data):
    # Get unique values for filters
    all_nks = sorted(list(set(d['nks'] for d in data)))
    all_ppl = sorted(list(set(d['ppl'] for d in data)))
    all_pml = sorted(list(set(d['pml'] for d in data)))
    
    json_data = json.dumps(data)
    
    html_content = f"""<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SUSENAS 2026 Dashboard</title>
    <link rel="icon" type="image/png" href="gemini.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --primary: #101828;
            --secondary: #344054;
            --accent: #7F56D9; /* Modern Purple used in SaaS */
            --bg-main: #F9FAFB;
            --surface: #FFFFFF;
            --border: #EAECF0;
            --text-main: #101828;
            --text-secondary: #475467;
            --text-tertiary: #667085;
            --shadow-sm: 0 1px 2px 0 rgba(16, 24, 40, 0.05);
            --shadow-md: 0 4px 6px -1px rgba(16, 24, 40, 0.1), 0 2px 4px -1px rgba(16, 24, 40, 0.06);
        }}
        
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        
        body {{
            font-family: 'Inter', sans-serif;
            background-color: var(--bg-main);
            color: var(--text-main);
            line-height: 1.5;
            min-height: 100vh;
        }}

        /* Main Content */
        .main-content {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 2.5rem 2rem;
        }}
        
        header {{
            margin-bottom: 2.5rem;
            text-align: center;
        }}
        
        h1 {{
            font-size: 2rem;
            font-weight: 600;
            color: var(--text-main);
            margin-bottom: 0.5rem;
        }}
        
        p.subtitle {{
            color: var(--text-tertiary);
            font-size: 1rem;
        }}
        
        /* Stats Grid */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2.5rem;
        }}
        
        .stat-card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: var(--shadow-sm);
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
        }}
        
        .stat-label {{
            font-size: 0.875rem;
            font-weight: 500;
            color: var(--text-secondary);
            margin-bottom: 0.5rem;
        }}
        
        .stat-value {{
            font-size: 2.25rem;
            font-weight: 600;
            color: var(--text-main);
            letter-spacing: -0.02em;
        }}

        /* Filter Section */
        .filter-section {{
            background: var(--surface);
            padding: 1rem;
            border: 1px solid var(--border);
            border-radius: 8px;
            margin-bottom: 1.5rem;
            display: flex;
            gap: 1rem;
            flex-wrap: wrap;
            align-items: center;
        }}
        
        input, select {{
            padding: 0.5rem 0.75rem;
            border: 1px solid var(--border);
            border-radius: 8px;
            font-family: inherit;
            color: var(--text-secondary);
            background: #fff;
            outline: none;
            font-size: 0.875rem;
            min-width: 150px;
        }}
        
        input:focus, select:focus {{
            border-color: var(--accent);
            box-shadow: 0 0 0 2px rgba(127, 86, 217, 0.1); /* Accent shadow */
        }}

        input[type="text"] {{
            min-width: 250px;
            padding-left: 2.5rem; /* Space for icon */
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' viewBox='0 0 24 24' stroke='%23667085'%3E%3Cpath stroke-linecap='round' stroke-linejoin='round' stroke-width='2' d='M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z'%3E%3C/path%3E%3C/svg%3E");
            background-repeat: no-repeat;
            background-position: 10px center;
        }}

        /* Table Section */
        .table-wrapper {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            box-shadow: var(--shadow-sm);
            overflow-x: auto; /* Allow header scrolling if needed */
        }}
        
        .table-header {{
            padding: 1.25rem 1.5rem;
            border-bottom: 1px solid var(--border);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .table-header h3 {{
            font-size: 1.125rem;
            font-weight: 600;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        
        th {{
            background: #F9FAFB;
            text-align: left;
            padding: 0.75rem 1.5rem;
            font-size: 0.75rem;
            font-weight: 500;
            color: var(--text-tertiary);
            text-transform: uppercase;
        }}
        
        td {{
            padding: 1rem 1.5rem;
            border-bottom: 1px solid var(--border);
            color: var(--text-secondary);
            font-size: 0.875rem;
            vertical-align: middle;
        }}
        
        tr:last-child td {{
            border-bottom: none;
        }}
        
        .name-cell {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}
        
        .avatar {{
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: #F2F4F7;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--text-secondary);
            font-weight: 600;
            font-size: 0.875rem;
        }}
        
        .user-info {{
            display: flex;
            flex-direction: column;
        }}
        
        .user-name {{
            font-weight: 500;
            color: var(--text-main);
        }}
        
        .user-sub {{
            font-size: 0.75rem;
            color: var(--text-tertiary);
        }}
        
        .badge {{
            display: inline-flex;
            align-items: center;
            padding: 0.25rem 0.625rem;
            border-radius: 16px;
            font-size: 0.75rem;
            font-weight: 500;
        }}

        .badge-purple {{ background: #F9F5FF; color: #6941C6; }}
        .badge-blue {{ background: #EFF8FF; color: #175CD3; }}
        .badge-green {{ background: #ECFDF3; color: #027A48; }}
        .badge-orange {{ background: #FFFAEB; color: #B54708; }}
        
        /* Pagination */
        .pagination {{
            padding: 1rem 1.5rem;
            border-top: 1px solid var(--border);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .btn-page {{
            padding: 0.5rem 0.875rem;
            border: 1px solid var(--border);
            background: var(--surface);
            border-radius: 8px;
            color: var(--text-secondary);
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
            font-family: inherit;
        }}
        
        .btn-page:hover:not(:disabled) {{
            background: #F9FAFB;
            color: var(--text-main);
        }}
        
        .btn-page:disabled {{
            opacity: 0.5;
            cursor: not-allowed;
        }}

        .page-text {{
            font-size: 0.875rem;
            color: var(--text-secondary);
        }}
        /* Footer */
        footer {{
            margin-top: 4rem;
            text-align: center;
            padding: 2rem;
            border-top: 1px solid var(--border);
            color: var(--text-tertiary);
            font-size: 0.875rem;
        }}

        footer a {{
            color: var(--text-secondary);
            text-decoration: none;
            font-weight: 600;
            transition: color 0.2s;
        }}

        footer a:hover {{
            color: var(--accent);
        }}

        /* Mobile Responsiveness */
        @media (max-width: 768px) {{
            .main-content {{
                padding: 1rem;
            }}
            
            h1 {{
                font-size: 1.5rem;
            }}
            
            .stats-grid {{
                grid-template-columns: 1fr;
                gap: 1rem;
            }}
            
            .filter-section {{
                flex-direction: column;
                align-items: stretch;
                gap: 0.75rem;
            }}
            
            input, select, input[type="text"] {{
                width: 100%;
                min-width: 0;
            }}
            
            .table-wrapper {{
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
            }}
            
            .table-header {{
                flex-direction: column;
                align-items: stretch;
                gap: 1rem;
            }}
            
            .table-header button {{
                width: 100%;
            }}
            
            .pagination {{
                flex-direction: column;
                gap: 1rem;
                text-align: center;
            }}
            
            .btn-page {{
                width: 100%;
            }}
        }}
    </style>
</head>
<body>

    <main class="main-content">
        <header>
            <h1>Dashboard DSRT Sampel Sementara</h1>
        </header>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">Total Responden</div>
                <div class="stat-value" id="totalCount">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Cakupan NKS</div>
                <div class="stat-value">{len(all_nks)}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Petugas Lapangan</div>
                <div class="stat-value">{len(all_ppl) + len(all_pml)}</div>
            </div>
        </div>

        <div class="filter-section">
            <input type="text" id="searchInput" placeholder="Search respondents...">
            <select id="nksFilter">
                <option value="">All NKS</option>
                {"".join(f'<option value="{n}">{n}</option>' for n in all_nks)}
            </select>
            <select id="pplFilter">
                <option value="">All PPL</option>
                {"".join(f'<option value="{p}">{p}</option>' for p in all_ppl)}
            </select>
            <select id="pmlFilter">
                <option value="">All PML</option>
                {"".join(f'<option value="{p}">{p}</option>' for p in all_pml)}
            </select>
            <select id="eduFilter">
                <option value="">All Education</option>
                <option value="1">&lt; SMP</option>
                <option value="2">SMP</option>
                <option value="3">SMA</option>
                <option value="4">&gt; SMA</option>
            </select>
        </div>

        <div class="table-wrapper">
            <div class="table-header">
                <h3>Respondent Data</h3>
                <button class="btn-page" onclick="exportData()" title="Not implemented">Export CSV</button>
            </div>
            <table>
                <thead>
                    <tr>
                        <th style="width: 300px;">Respondent Name</th>
                        <th>Location (NKS)</th>
                        <th>Address</th>
                        <th>Officer (PPL/PML)</th>
                        <th>Education</th>
                    </tr>
                </thead>
                <tbody id="tableBody">
                    <!-- Data here -->
                </tbody>
            </table>
            
            <div class="pagination">
                <button class="btn-page" id="prevBtn" onclick="changePage(-1)">Previous</button>
                <span class="page-text" id="pageInfo">Page 1 of 10</span>
                <button class="btn-page" id="nextBtn" onclick="changePage(1)">Next</button>
            </div>
        </div>

        <footer>
            Made with ❤️ By <a href="https://albertas.my.id" target="_blank">Albert Assidiq</a>
        </footer>
    </main>

<script>
    const rawData = {json_data};
    let currentFilteredData = [...rawData];
    let currentPage = 1;
    const itemsPerPage = 10;

    const tableBody = document.getElementById('tableBody');
    const searchInput = document.getElementById('searchInput');
    const nksFilter = document.getElementById('nksFilter');
    const pplFilter = document.getElementById('pplFilter');
    const pmlFilter = document.getElementById('pmlFilter');
    const eduFilter = document.getElementById('eduFilter');
    const totalCountEl = document.getElementById('totalCount');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const pageInfo = document.getElementById('pageInfo');

    function getInitials(name) {{
        return name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase();
    }}

    function renderTable() {{
        tableBody.innerHTML = '';
        
        if (currentFilteredData.length === 0) {{
            tableBody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding: 3rem;">No data found</td></tr>';
            totalCountEl.textContent = '0';
            pageInfo.textContent = 'Page 0 of 0';
            prevBtn.disabled = true;
            nextBtn.disabled = true;
            return;
        }}
        
        totalCountEl.textContent = currentFilteredData.length;

        // Pagination
        const totalPages = Math.ceil(currentFilteredData.length / itemsPerPage);
        if (currentPage > totalPages) currentPage = 1;
        
        const startIndex = (currentPage - 1) * itemsPerPage;
        const endIndex = startIndex + itemsPerPage;
        const pageData = currentFilteredData.slice(startIndex, endIndex);
        
        pageData.forEach(item => {{
            const row = document.createElement('tr');
            
            // Generate styles
            const initials = getInitials(item.nama);
            
            let badgeClass = 'badge-purple';
            if (item.pendidikan === '< SMP') badgeClass = 'badge-orange';
            else if (item.pendidikan === 'SMP') badgeClass = 'badge-blue';
            else if (item.pendidikan === 'SMA') badgeClass = 'badge-green';
            
            row.innerHTML = `
                <td>
                    <div class="name-cell">
                        <div class="avatar">${{initials}}</div>
                        <div class="user-info">
                            <div class="user-name">${{item.nama}}</div>
                            <div class="user-sub">NUS: ${{item.ruta}} • KK: ${{item.kk}}</div>
                        </div>
                    </div>
                </td>
                <td>
                    <div style="font-weight: 500;">${{item.nks}}</div>
                    <div style="color: #667085; font-size: 0.75rem;">${{item.sls}}</div>
                </td>
                <td>
                   ${{item.alamat}}
                </td>
                <td>
                    <div style="font-size: 0.8rem;">
                        <div style="margin-bottom: 2px;"><strong>PPL:</strong> ${{item.ppl}}</div>
                        <div><strong>PML:</strong> ${{item.pml}}</div>
                    </div>
                </td>
                <td>
                    <span class="badge ${{badgeClass}}">${{item.pendidikan}}</span>
                </td>
            `;
            tableBody.appendChild(row);
        }});

        // Update Controls
        pageInfo.textContent = `Page ${{currentPage}} of ${{totalPages}}`;
        prevBtn.disabled = currentPage === 1;
        nextBtn.disabled = currentPage === totalPages;
    }}

    function changePage(delta) {{
        currentPage += delta;
        renderTable();
    }}

    // --- Dynamic Dropdown Logic ---
    function updateSelectOptions(selectEl, options, currentValue, defaultLabel) {{
        // Keep "All" option
        selectEl.innerHTML = `<option value="">${{defaultLabel}}</option>`;
        
        options.forEach(opt => {{
            const option = document.createElement('option');
            option.value = opt;
            option.textContent = opt;
            selectEl.appendChild(option);
        }});
        
        // Restore selection if it still exists in the new options
        if (options.includes(currentValue)) {{
            selectEl.value = currentValue;
        }} else {{
            selectEl.value = "";
        }}
    }}

    function getFilteredData(msg) {{
        // Returns data filtered by ALL inputs EXCEPT the one specified in 'msg' (excludeKey)
        const term = searchInput.value.toLowerCase();
        const nks = nksFilter.value;
        const ppl = pplFilter.value;
        const pml = pmlFilter.value;
        const edu = eduFilter.value;

        return rawData.filter(item => {{
            const matchesSearch = 
                item.nama.toLowerCase().includes(term) || 
                item.alamat.toLowerCase().includes(term);
                
            const matchesNks = msg === 'nks' || nks === '' || item.nks === nks;
            const matchesPpl = msg === 'ppl' || ppl === '' || item.ppl === ppl;
            const matchesPml = msg === 'pml' || pml === '' || item.pml === pml;
            const matchesEdu = msg === 'edu' || edu === '' || item.pendidikan_code === edu;
            
            return matchesSearch && matchesNks && matchesPpl && matchesPml && matchesEdu;
        }});
    }}

    function updateDropdowns() {{
        // NKS Options (depend on PPL, PML, Edu, Search)
        const nksData = getFilteredData('nks');
        const uniqueNks = [...new Set(nksData.map(d => d.nks))].sort();
        updateSelectOptions(nksFilter, uniqueNks, nksFilter.value, "All NKS");

        // PPL Options (depend on NKS, PML, Edu, Search)
        const pplData = getFilteredData('ppl');
        const uniquePpl = [...new Set(pplData.map(d => d.ppl))].sort();
        updateSelectOptions(pplFilter, uniquePpl, pplFilter.value, "All PPL");

        // PML Options (depend on NKS, PPL, Edu, Search)
        const pmlData = getFilteredData('pml');
        const uniquePml = [...new Set(pmlData.map(d => d.pml))].sort();
        updateSelectOptions(pmlFilter, uniquePml, pmlFilter.value, "All PML");
    }}

    function filterData(event) {{
        // If event comes from a dropdown, strictly we might want to update OTHERS.
        // But simplifying: update all dropdowns based on current state (excluding themselves).
        
        // 1. First, calculate the data for the Table (Apply ALL filters)
        currentFilteredData = getFilteredData('none'); 
        
        // 2. Update Dropdown Options dynamically
        updateDropdowns();

        // 3. Render
        currentPage = 1;
        renderTable();
    }}

    // Init
    // Populate initial dropdowns with all values first? 
    // Actually getFilteredData('nks') with all empty will return all NKS.
    updateDropdowns(); 
    currentFilteredData = rawData; // Initial full load
    renderTable();
    
    // Listeners
    searchInput.addEventListener('input', filterData);
    nksFilter.addEventListener('change', filterData);
    pplFilter.addEventListener('change', filterData);
    pmlFilter.addEventListener('change', filterData);
    eduFilter.addEventListener('change', filterData);
</script>

</body>
</html>"""

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"Successfully generated dashboard at: {OUTPUT_FILE}")

if __name__ == "__main__":
    # Update output to index.html for GitHub Pages compatibility
    OUTPUT_FILE = os.path.join(LOG_DIR, 'index.html')
    
    staff_map = load_staff_data(ALOKASI_FILE)
    logs_data = parse_logs(LOG_DIR, staff_map)
    generate_html(logs_data)
