#!/usr/bin/env python3
"""Generate EPUB from System Design Primer content."""

import os
import re
from pathlib import Path
from ebooklib import epub
import markdown

# Configuration
REPO_DIR = Path('/home/user/system-design-primer')
IMAGES_DIR = REPO_DIR / 'images'
OUTPUT_FILE = REPO_DIR / 'system-design-primer.epub'

def read_markdown_file(filepath):
    """Read a markdown file and return its content."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()

def get_solution_files():
    """Get all solution README files."""
    solutions_dir = REPO_DIR / 'solutions' / 'system_design'
    solution_files = []

    if solutions_dir.exists():
        for item in sorted(solutions_dir.iterdir()):
            if item.is_dir() and 'template' not in item.name:
                readme = item / 'README.md'
                if readme.exists():
                    solution_files.append((item.name, readme))

    return solution_files

def fix_image_paths(content, chapter_name='main'):
    """Fix image paths in markdown content."""
    # Replace relative image paths with epub internal paths
    # Handle various markdown image formats
    patterns = [
        (r'!\[([^\]]*)\]\(images/([^)]+)\)', r'![\1](images/\2)'),
        (r'!\[([^\]]*)\]\(\./images/([^)]+)\)', r'![\1](images/\2)'),
        (r'<img src="images/([^"]+)"', r'<img src="images/\1"'),
        (r'<img src="\./images/([^"]+)"', r'<img src="images/\1"'),
    ]

    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)

    return content

def convert_md_to_html(md_content):
    """Convert markdown to HTML."""
    # Configure markdown extensions
    extensions = [
        'markdown.extensions.fenced_code',
        'markdown.extensions.tables',
        'markdown.extensions.codehilite',
        'markdown.extensions.toc',
    ]

    html = markdown.markdown(md_content, extensions=extensions)
    return html

def create_epub():
    """Create the EPUB file."""
    book = epub.EpubBook()

    # Set metadata
    book.set_identifier('system-design-primer-2024')
    book.set_title('System Design Primer')
    book.set_language('en')
    book.add_author('Donne Martin')

    # Add CSS styling
    css_content = '''
    body {
        font-family: Georgia, serif;
        line-height: 1.6;
        margin: 1em;
    }
    h1, h2, h3, h4, h5, h6 {
        font-family: Arial, sans-serif;
        margin-top: 1.5em;
        margin-bottom: 0.5em;
    }
    h1 { font-size: 2em; border-bottom: 2px solid #333; padding-bottom: 0.3em; }
    h2 { font-size: 1.5em; border-bottom: 1px solid #666; padding-bottom: 0.2em; }
    h3 { font-size: 1.3em; }
    code {
        font-family: 'Courier New', monospace;
        background-color: #f4f4f4;
        padding: 0.2em 0.4em;
        border-radius: 3px;
        font-size: 0.9em;
    }
    pre {
        background-color: #f4f4f4;
        padding: 1em;
        overflow-x: auto;
        border-radius: 5px;
        border: 1px solid #ddd;
    }
    pre code {
        background-color: transparent;
        padding: 0;
    }
    table {
        border-collapse: collapse;
        width: 100%;
        margin: 1em 0;
    }
    th, td {
        border: 1px solid #ddd;
        padding: 0.5em;
        text-align: left;
    }
    th {
        background-color: #f4f4f4;
    }
    img {
        max-width: 100%;
        height: auto;
    }
    blockquote {
        border-left: 4px solid #ddd;
        margin: 1em 0;
        padding-left: 1em;
        color: #666;
    }
    a {
        color: #0066cc;
    }
    ul, ol {
        margin: 1em 0;
        padding-left: 2em;
    }
    li {
        margin: 0.3em 0;
    }
    '''

    nav_css = epub.EpubItem(
        uid='style_nav',
        file_name='style/nav.css',
        media_type='text/css',
        content=css_content
    )
    book.add_item(nav_css)

    chapters = []

    # Add images
    print("Adding images...")
    image_items = {}
    if IMAGES_DIR.exists():
        for img_file in IMAGES_DIR.iterdir():
            if img_file.suffix.lower() in ['.png', '.jpg', '.jpeg', '.gif', '.svg']:
                with open(img_file, 'rb') as f:
                    img_content = f.read()

                # Determine media type
                media_type = {
                    '.png': 'image/png',
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.gif': 'image/gif',
                    '.svg': 'image/svg+xml',
                }.get(img_file.suffix.lower(), 'image/png')

                img_item = epub.EpubItem(
                    uid=f'img_{img_file.stem}',
                    file_name=f'images/{img_file.name}',
                    media_type=media_type,
                    content=img_content
                )
                book.add_item(img_item)
                image_items[img_file.name] = img_item
                print(f"  Added: {img_file.name}")

    # Read main README
    print("\nProcessing main README...")
    main_readme = REPO_DIR / 'README.md'
    main_content = read_markdown_file(main_readme)
    main_content = fix_image_paths(main_content)
    main_html = convert_md_to_html(main_content)

    # Create main chapter
    main_chapter = epub.EpubHtml(
        title='System Design Primer',
        file_name='main.xhtml',
        lang='en'
    )
    main_chapter.content = f'''
    <html>
    <head>
        <title>System Design Primer</title>
        <link rel="stylesheet" type="text/css" href="style/nav.css"/>
    </head>
    <body>
    {main_html}
    </body>
    </html>
    '''
    main_chapter.add_item(nav_css)
    book.add_item(main_chapter)
    chapters.append(main_chapter)

    # Add solution chapters
    print("\nProcessing solution files...")
    solution_files = get_solution_files()

    for sol_name, sol_path in solution_files:
        print(f"  Processing: {sol_name}")
        sol_content = read_markdown_file(sol_path)
        sol_content = fix_image_paths(sol_content, sol_name)
        sol_html = convert_md_to_html(sol_content)

        # Format title
        title = sol_name.replace('_', ' ').title()

        chapter = epub.EpubHtml(
            title=f'Solution: {title}',
            file_name=f'solution_{sol_name}.xhtml',
            lang='en'
        )
        chapter.content = f'''
        <html>
        <head>
            <title>Solution: {title}</title>
            <link rel="stylesheet" type="text/css" href="style/nav.css"/>
        </head>
        <body>
        <h1>Solution: {title}</h1>
        {sol_html}
        </body>
        </html>
        '''
        chapter.add_item(nav_css)
        book.add_item(chapter)
        chapters.append(chapter)

    # Create table of contents
    book.toc = tuple(chapters)

    # Add navigation files
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    # Define spine
    book.spine = ['nav'] + chapters

    # Write EPUB file
    print(f"\nWriting EPUB to {OUTPUT_FILE}...")
    epub.write_epub(str(OUTPUT_FILE), book, {})

    print(f"\nSuccess! EPUB created: {OUTPUT_FILE}")
    print(f"File size: {OUTPUT_FILE.stat().st_size / 1024:.1f} KB")

    return OUTPUT_FILE

if __name__ == '__main__':
    create_epub()
