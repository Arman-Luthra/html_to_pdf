#!/usr/bin/env python3
import sys
import re
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).parent.resolve()
FONT_PATH = SCRIPT_DIR / "Gerstner-Programm-Medium.otf"

def get_font_base64():
    with open(FONT_PATH, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')

def get_footer_template():
    font_b64 = get_font_base64()
    return f'''
<style>
@font-face {{
    font-family: 'Gerstner';
    src: url('data:font/otf;base64,{font_b64}') format('opentype');
}}
</style>
<div style="width: 100%; font-family: 'Gerstner', sans-serif; font-size: 9px; color: #999; text-align: right; padding-right: 0.5in;">
    Generated using <a href="https://skop.dev" style="color: #999; text-decoration: none;">skop.dev</a>
</div>
'''

def get_base_css():
    font_b64 = get_font_base64()
    return """
@font-face {
    font-family: 'Gerstner';
    src: url('data:font/otf;base64,""" + font_b64 + """') format('opentype');
    font-weight: 500;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Helvetica Neue', sans-serif;
    font-size: 11pt;
    line-height: 1.65;
    color: #1a1a1a;
    padding: 0;
}

p {
    margin-bottom: 0.6em;
}

strong, b {
    font-family: 'Gerstner', -apple-system, BlinkMacSystemFont, 'SF Pro Display', sans-serif;
    font-weight: 500;
    letter-spacing: -0.01em;
}

u {
    text-decoration: none;
    border-bottom: 2px solid #1a1a1a;
    padding-bottom: 1px;
}

ul, ol {
    margin-left: 1.5em;
    margin-bottom: 0.75em;
    padding-left: 0.5em;
}

li {
    margin-bottom: 0.4em;
}

h1, h2, h3, h4, h5, h6 {
    font-family: 'Gerstner', -apple-system, BlinkMacSystemFont, 'SF Pro Display', sans-serif;
    font-weight: 500;
    margin-top: 1.5em;
    margin-bottom: 0.5em;
    letter-spacing: -0.02em;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 1em 0;
}

td, th {
    padding: 0.5em 0.75em;
    text-align: left;
    border-bottom: 1px solid #e0e0e0;
}

th {
    font-family: 'Gerstner', -apple-system, BlinkMacSystemFont, 'SF Pro Display', sans-serif;
    font-weight: 500;
}
"""

def clean_html(html_content):
    html_content = re.sub(r'style="[^"]*font-family:[^"]*"', '', html_content)
    html_content = re.sub(r'style="[^"]*font-size:[^"]*"', '', html_content)
    html_content = html_content.replace('&nbsp;', ' ')
    html_content = re.sub(r'<p>\s*</p>', '', html_content)
    html_content = re.sub(r'<p style="[^"]*">\s*</p>', '', html_content)
    return html_content

def wrap_html(html_content):
    cleaned = clean_html(html_content)
    css = get_base_css()
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>{css}</style>
</head>
<body>
{cleaned}
</body>
</html>"""

def convert_html_to_pdf(input_path, output_path=None):
    input_path = Path(input_path)
    
    if output_path is None:
        output_path = input_path.with_suffix('.pdf')
    else:
        output_path = Path(output_path)
    
    with open(input_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    full_html = wrap_html(html_content)
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(full_html, wait_until='networkidle')
        page.pdf(
            path=str(output_path),
            format='Letter',
            margin={
                'top': '1in',
                'bottom': '1in',
                'left': '1.25in',
                'right': '1.25in'
            },
            print_background=True,
            display_header_footer=True,
            header_template='<span></span>',
            footer_template=get_footer_template()
        )
        browser.close()
    
    print(f"Created: {output_path}")
    return output_path

def convert_directory(directory_path, output_dir=None):
    directory_path = Path(directory_path)
    
    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    
    html_files = list(directory_path.glob('*.html'))
    
    if not html_files:
        print(f"No HTML files found in {directory_path}")
        return []
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        
        for html_file in html_files:
            if output_dir:
                output_path = output_dir / html_file.with_suffix('.pdf').name
            else:
                output_path = html_file.with_suffix('.pdf')
            
            with open(html_file, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            full_html = wrap_html(html_content)
            
            page = browser.new_page()
            page.set_content(full_html, wait_until='networkidle')
            page.pdf(
                path=str(output_path),
                format='Letter',
                margin={
                    'top': '1in',
                    'bottom': '1in',
                    'left': '1.25in',
                    'right': '1.25in'
                },
                print_background=True,
                display_header_footer=True,
                header_template='<span></span>',
                footer_template=get_footer_template()
            )
            page.close()
            
            print(f"Created: {output_path}")
            results.append(output_path)
        
        browser.close()
    
    return results

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python convert.py <file.html>              Convert single file")
        print("  python convert.py <directory>              Convert all HTML in directory")
        print("  python convert.py <file.html> <out.pdf>    Convert with custom output")
        sys.exit(1)
    
    input_path = Path(sys.argv[1])
    
    if input_path.is_file():
        output_path = sys.argv[2] if len(sys.argv) > 2 else None
        convert_html_to_pdf(input_path, output_path)
    elif input_path.is_dir():
        output_dir = sys.argv[2] if len(sys.argv) > 2 else None
        convert_directory(input_path, output_dir)
    else:
        print(f"Error: {input_path} not found")
        sys.exit(1)
