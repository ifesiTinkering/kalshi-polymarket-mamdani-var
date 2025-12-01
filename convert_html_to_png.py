"""
Convert Plotly HTML charts to high-resolution PNG files.
"""

import os

# First, let's try using kaleido (preferred for Plotly)
try:
    import plotly.io as pio
    from bs4 import BeautifulSoup
    import json
    import re

    def extract_plotly_figure_from_html(html_path):
        """Extract Plotly figure data from HTML file."""
        with open(html_path, 'r') as f:
            html_content = f.read()

        # Find the Plotly JSON data in the HTML
        # Plotly embeds data in a script that calls Plotly.newPlot
        pattern = r'Plotly\.newPlot\(\s*["\'][\w-]+["\']\s*,\s*(\[.*?\])\s*,\s*(\{.*?\})\s*,\s*\{.*?\}\s*\)'
        match = re.search(pattern, html_content, re.DOTALL)

        if match:
            data_str = match.group(1)
            layout_str = match.group(2)

            # Parse JSON
            data = json.loads(data_str)
            layout = json.loads(layout_str)

            return {'data': data, 'layout': layout}

        # Alternative pattern for different Plotly HTML format
        pattern2 = r'var\s+data\s*=\s*(\[.*?\]);'
        pattern3 = r'var\s+layout\s*=\s*(\{.*?\});'

        data_match = re.search(pattern2, html_content, re.DOTALL)
        layout_match = re.search(pattern3, html_content, re.DOTALL)

        if data_match and layout_match:
            data = json.loads(data_match.group(1))
            layout = json.loads(layout_match.group(1))
            return {'data': data, 'layout': layout}

        return None

    html_files = [
        'polymarket_mamdani_price_chart.html',
        'polymarket_mamdani_price_chart_fast.html',
        'kalshi_mamdani_price_chart.html'
    ]

    base_dir = '/Users/ifesionubogu/Desktop/PRICE_DISCOVERY_KALSHI_POLY/KALSHI_MAMDANI_TRADES'

    for html_file in html_files:
        html_path = os.path.join(base_dir, html_file)
        if os.path.exists(html_path):
            print(f"Processing {html_file}...")
            fig_dict = extract_plotly_figure_from_html(html_path)

            if fig_dict:
                import plotly.graph_objects as go
                fig = go.Figure(fig_dict)

                # Save as high-res PNG
                png_name = html_file.replace('.html', '_highres.png')
                png_path = os.path.join(base_dir, png_name)

                fig.write_image(png_path, width=1920, height=1080, scale=2)
                print(f"  Saved: {png_name}")
            else:
                print(f"  Could not extract figure data from {html_file}")
        else:
            print(f"  File not found: {html_file}")

except ImportError as e:
    print(f"Missing package: {e}")
    print("Installing required packages...")
    import subprocess
    subprocess.run(['pip3', 'install', 'kaleido', 'beautifulsoup4'])
    print("Please run this script again after installation.")
