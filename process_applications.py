import sys
import os
import re
from datetime import datetime
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# =============================================================================
# UTILS
# =============================================================================

def shorten_role_name(role):
    """Abbreivates role names for cleaner filenames."""
    role = role.replace("Site Reliability Engineer", "SRE")
    role = role.replace("Software Engineer", "SWE")
    role = role.replace("Engineer", "Eng")
    role = role.replace("Senior", "Sr")
    role = role.replace("Infrastructure", "Infra")
    role = role.replace("Manager", "Mgr")
    return role

def apply_list_bullet(paragraph, num_id=2, ilvl=0):
    """Applies Word's native bullet list numPr — matches the base resume's bullet style."""
    pPr = paragraph._p.get_or_add_pPr()
    numPr = OxmlElement('w:numPr')
    ilvl_el = OxmlElement('w:ilvl')
    ilvl_el.set(qn('w:val'), str(ilvl))
    numId_el = OxmlElement('w:numId')
    numId_el.set(qn('w:val'), str(num_id))
    numPr.append(ilvl_el)
    numPr.append(numId_el)
    pPr.append(numPr)

def format_run(run, font_name='Helvetica', font_size=11, bold=False, italic=False):
    """Applies strict formatting to a text run."""
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.bold = bold
    run.italic = italic

# =============================================================================
# RESUME CONVERTER (Markdown -> DOCX)
# =============================================================================

def delete_paragraph(paragraph):
    p = paragraph._element
    p.getparent().remove(p)
    p._p = p._element = None

def apply_markdown_formatting(paragraph, text, base_font_size=11, force_bold=False):
    """Parses markdown bold (**) and italic (*) and applies formatting."""
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = paragraph.add_run(part[2:-2])
            format_run(run, font_name='Helvetica', font_size=base_font_size, bold=True)
        else:
            sub_parts = re.split(r'(\*.*?\*)', part)
            for sub_part in sub_parts:
                if sub_part.startswith('*') and sub_part.endswith('*'):
                    run = paragraph.add_run(sub_part[1:-1])
                    is_bold = True if force_bold else False
                    format_run(run, font_name='Helvetica', font_size=base_font_size, bold=is_bold, italic=True)
                else:
                    if sub_part:
                        run = paragraph.add_run(sub_part)
                        is_bold = True if force_bold else False
                        format_run(run, font_name='Helvetica', font_size=base_font_size, bold=is_bold)

def convert_md_to_docx(md_path, template_path, output_path):
    """Converts a Markdown resume to a formatted DOCX."""
    if not os.path.exists(md_path):
        print(f"Skipping (Missing MD): {md_path}")
        return

    doc = Document(template_path)
    
    # Clear existing content
    for p in list(doc.paragraphs):
        delete_paragraph(p)
    for t in list(doc.tables):
        t._element.getparent().remove(t._element)

    with open(md_path, 'r') as f:
        lines = f.readlines()

    prev_type = None

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
        
        current_type = 'text'
        
        # 1. NAME (Title)
        if i == 0 and line.startswith('# '):
            current_type = 'title'
            text = line[2:]
            p = doc.add_paragraph()
            apply_markdown_formatting(p, text, base_font_size=20, force_bold=True)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)

        # 2. SECTION HEADER
        elif line.startswith('## ') or (line.startswith('# ') and i > 0):
            current_type = 'header'
            text = line.lstrip('# ').title()
            p = doc.add_paragraph()
            apply_markdown_formatting(p, text, base_font_size=14, force_bold=True)
            p.paragraph_format.space_before = Pt(24)
            p.paragraph_format.space_after = Pt(8)

        # 3. COMPANY / ROLE
        elif line.startswith('**'):
            text = line
            p = doc.add_paragraph()
            apply_markdown_formatting(p, text, base_font_size=11)
            
            if prev_type == 'company':
                current_type = 'role'
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(6)
            else:
                current_type = 'company'
                if prev_type in ['bullet', 'text']:
                    p.paragraph_format.space_before = Pt(12)
                else:
                    p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)

        # 4. BULLET POINTS
        elif line.startswith('* ') or line.startswith('- '):
            current_type = 'bullet'
            text = line[2:]
            p = doc.add_paragraph()
            apply_markdown_formatting(p, text, base_font_size=11)
            apply_list_bullet(p)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)

        # 5. NORMAL TEXT
        else:
            current_type = 'text'
            text = line
            p = doc.add_paragraph()
            apply_markdown_formatting(p, text, base_font_size=11)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)

        prev_type = current_type

    doc.save(output_path)
    print(f"Generated Resume: {output_path}")

# =============================================================================
# COVER LETTER GENERATOR
# =============================================================================


def create_cover_letter_doc(company, role, output_path, md_path=None):
    """Generates a professional cover letter in DOCX.
    
    If md_path is provided and exists, converts markdown to DOCX.
    Otherwise, uses the generic template.
    """
    # Try to use custom markdown cover letter first
    if md_path and os.path.exists(md_path):
        doc = Document()
        
        with open(md_path, 'r') as f:
            lines = f.readlines()
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            
            p = doc.add_paragraph()
            apply_markdown_formatting(p, line, base_font_size=11)
            
            # Adjust spacing based on content
            if i == 0:  # Name
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
            elif 'linkedin.com' in line or '@gmail.com' in line:  # Contact info
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(12)
            elif any(month in line for month in ['January', 'February', 'March', 'April', 'May', 'June', 
                                                   'July', 'August', 'September', 'October', 'November', 'December']):  # Date
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(12)
            elif line.startswith('Dear') or line.startswith('Hiring Manager'):  # Salutation
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(12)
            elif line.startswith('Sincerely'):  # Sign off
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(24)
            else:  # Body paragraphs
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(12)
                p.paragraph_format.line_spacing = 1.15
        
        doc.save(output_path)
        print(f"Generated Cover Letter (from markdown): {output_path}")
        return
    
    # Fallback to generic template if no custom markdown exists
    doc = Document()
    
    # Header
    p = doc.add_paragraph()
    run = p.add_run("Prasanth Miriyala")
    format_run(run, font_size=20, bold=True)
    p.paragraph_format.space_after = Pt(0)
    
    p = doc.add_paragraph()
    run = p.add_run("904-434-2894 | Prasanth.p515@gmail.com | linkedin.com/in/prasanthmiriyala")
    format_run(run, font_size=11)
    p.paragraph_format.space_after = Pt(12)
    
    # Date
    p = doc.add_paragraph()
    run = p.add_run(datetime.now().strftime("%B %d, %Y"))
    format_run(run, font_size=11)
    p.paragraph_format.space_after = Pt(12)
    
    # Salutation
    p = doc.add_paragraph()
    run = p.add_run(f"Hiring Manager")
    format_run(run, font_size=11)
    p.add_run("\n")
    run = p.add_run(f"{company}")
    format_run(run, font_size=11)
    p.paragraph_format.space_after = Pt(12)
    
    p = doc.add_paragraph()
    run = p.add_run(f"Dear Hiring Team,")
    format_run(run, font_size=11)
    p.paragraph_format.space_after = Pt(12)
    
    # Body Content
    body_text = [
        f"I am writing to express my strong interest in the {role} position at {company}. With over 14 years of experience in DevOps, Site Reliability Engineering, and Cloud Infrastructure, I am excited about the opportunity to contribute to your engineering team.",
        "Throughout my career, particularly in my recent role as a Staff/Lead Engineer at ETS, I have specialized in building resilient, scalable systems on AWS. I have successfully architected multi-region disaster recovery solutions, optimized Kubernetes platforms for high-volume workloads, and championed 'Infrastructure as Code' best practices that accelerated developer velocity.",
        f"I admire {company}'s work and believe my background in designing high-concurrency distributed systems and leading reliability initiatives aligns perfectly with your goals. I am eager to bring my expertise in Kubernetes, Terraform, and Observability to help {company} continue to deliver exceptional value.",
        f"Thank you for your time and consideration. I look forward to the possibility of discussing how my experience and technical leadership can make a positive impact at {company}."
    ]
    
    for block in body_text:
        p = doc.add_paragraph()
        run = p.add_run(block)
        format_run(run, font_size=11)
        p.paragraph_format.space_after = Pt(12)
        p.paragraph_format.line_spacing = 1.15
        
    # Sign off
    p = doc.add_paragraph()
    run = p.add_run("Sincerely,")
    format_run(run, font_size=11)
    p.paragraph_format.space_after = Pt(24)
    
    p = doc.add_paragraph()
    run = p.add_run("Prasanth Miriyala")
    format_run(run, font_size=11)

    doc.save(output_path)
    print(f"Generated Cover Letter (generic template): {output_path}")


# =============================================================================
# MAIN PROCESSOR
# =============================================================================

def process_applications():
    base_dir = "applications"
    # Use the base resume as the style template since python-docx handles it better than the .dotx file
    template_path = "base_resume/Prasanth_Miriyala_2025_DevOps.docx"
    
    if not os.path.exists(base_dir):
        print(f"Directory {base_dir} not found.")
        return

    print("Starting Application Processing...")
    
    for item in os.listdir(base_dir):
        full_path = os.path.join(base_dir, item)
        if os.path.isdir(full_path):
            # Support both naming conventions:
            #   Legacy:  YYYY-MM-DD - Company - Role
            #   Current: YYYY-MM-DD__Company__Role
            if "__" in item:
                parts = item.split("__")
                if len(parts) >= 3:
                    date = parts[0]
                    company = parts[1].replace("-", " ")
                    full_role = " ".join(parts[2:]).replace("-", " ")
                else:
                    continue
            elif " - " in item:
                parts = item.split(" - ")
                if len(parts) >= 3:
                    date = parts[0]
                    company = parts[1]
                    full_role = " - ".join(parts[2:])
                else:
                    continue
            elif len(item) > 10 and item[4] == '-' and item[7] == '-' and item[10] == '-':
                # YYYY-MM-DD-company-role (all-dash convention)
                rest = item[11:]  # strip date prefix
                dash_idx = rest.find('-')
                if dash_idx == -1:
                    continue
                date = item[:10]
                company = rest[:dash_idx].replace("-", " ")
                full_role = rest[dash_idx+1:].replace("-", " ")
            else:
                continue

            # 1. Determine Short Filenames
            short_role = shorten_role_name(full_role)
            safe_short_role = short_role.replace(" ", "_").replace("/", "-")

            resume_filename = f"Prasanth_Miriyala_{safe_short_role}_2026.docx"
            cl_filename = f"Prasanth_Miriyala_{safe_short_role}_Cover_Letter_2026.docx"

            resume_path = os.path.join(full_path, resume_filename)
            cl_path = os.path.join(full_path, cl_filename)
            resume_md_path = os.path.join(full_path, "Tailored_Resume.md")
            cl_md_path = os.path.join(full_path, "Tailored_Cover_Letter.md")

            # 2. Convert Resume
            # Only if MD exists
            if os.path.exists(resume_md_path):
                convert_md_to_docx(resume_md_path, template_path, resume_path)

            # 3. Generate Cover Letter (from markdown if exists, otherwise generic)
            create_cover_letter_doc(company, full_role, cl_path, md_path=cl_md_path)

if __name__ == "__main__":
    process_applications()

