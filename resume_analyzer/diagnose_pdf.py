"""
PDF Diagnosis Tool
Helps identify why a PDF is failing to extract text
"""

import sys
import os

def diagnose_pdf(file_path):
    """Diagnose a PDF file to identify extraction issues"""
    
    print("=" * 70)
    print("PDF Diagnosis Tool")
    print("=" * 70)
    print(f"\nAnalyzing: {file_path}")
    print()
    
    # Check file exists and is readable
    if not os.path.exists(file_path):
        print("✗ File not found!")
        return False
    
    file_size = os.path.getsize(file_path)
    print(f"✓ File exists (Size: {file_size} bytes)")
    
    if file_size == 0:
        print("✗ File is empty!")
        return False
    
    if not os.access(file_path, os.R_OK):
        print("✗ File is not readable (permission denied)")
        return False
    
    print("✓ File is readable")
    print()
    
    # Test PyPDF2
    print("-" * 70)
    print("Testing PyPDF2 (standard text extraction):")
    print("-" * 70)
    
    try:
        import PyPDF2
        print("✓ PyPDF2 is installed")
        
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            num_pages = len(reader.pages)
            print(f"✓ PDF has {num_pages} pages")
            
            total_text = ""
            pages_with_text = 0
            pages_without_text = 0
            
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and len(text.strip()) > 0:
                    pages_with_text += 1
                    total_text += text + "\n"
                else:
                    pages_without_text += 1
            
            print(f"✓ Pages with text: {pages_with_text}")
            print(f"✓ Pages without text: {pages_without_text}")
            print(f"✓ Total text extracted: {len(total_text)} characters")
            
            if total_text and len(total_text.strip()) > 20:
                print(f"\n✓✓✓ SUCCESS: PDF can be extracted using PyPDF2!")
                print(f"\nFirst 300 characters of extracted text:")
                print("-" * 70)
                print(total_text[:300])
                print("-" * 70)
                return True
            else:
                print(f"\n⚠ PyPDF2: Could not extract meaningful text")
                print("This suggests the PDF is image-based (scanned)")
                
    except Exception as e:
        print(f"✗ PyPDF2 error: {str(e)}")
    
    print()
    
    # Test pdfplumber
    print("-" * 70)
    print("Testing pdfplumber (alternative text extraction):")
    print("-" * 70)
    
    try:
        import pdfplumber
        print("✓ pdfplumber is installed")
        
        with pdfplumber.open(file_path) as pdf:
            num_pages = len(pdf.pages)
            print(f"✓ PDF has {num_pages} pages")
            
            total_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    total_text += text + "\n"
            
            if total_text and len(total_text.strip()) > 20:
                print(f"✓✓ pdfplumber extracted {len(total_text)} characters")
                print("\nFirst 300 characters:")
                print("-" * 70)
                print(total_text[:300])
                print("-" * 70)
                return True
            else:
                print(f"⚠ pdfplumber: Could not extract meaningful text")
                
    except ImportError:
        print("✗ pdfplumber not installed (optional)")
    except Exception as e:
        print(f"✗ pdfplumber error: {str(e)}")
    
    print()
    
    # Test OCR
    print("-" * 70)
    print("Testing OCR (for image-based PDFs):")
    print("-" * 70)
    
    try:
        from pdf2image import convert_from_path
        print("✓ pdf2image is installed")
    except ImportError:
        print("✗ pdf2image not installed (needed for OCR)")
        print("  Install with: pip install pdf2image")
        return False
    
    try:
        import pytesseract
        print("✓ pytesseract is installed")
    except ImportError:
        print("✗ pytesseract not installed (needed for OCR)")
        print("  Install with: pip install pytesseract")
        return False
    
    # Test Tesseract executable
    try:
        result = pytesseract.pytesseract.pytesseract_cmd
        print(f"✓ Tesseract path configured: {result}")
    except:
        print("⚠ Tesseract path not explicitly configured (checking default locations)")
        import subprocess
        try:
            subprocess.run(['tesseract', '--version'], capture_output=True, check=True)
            print("✓ Tesseract found in system PATH")
        except:
            print("✗ Tesseract not found!")
            print("  Download from: https://github.com/UB-Mannheim/tesseract/wiki")
            return False
    
    # Try OCR
    try:
        from PIL import Image
        print("✓ Pillow is installed")
        
        images = convert_from_path(file_path)
        print(f"✓ PDF converted to {len(images)} images")
        
        ocr_text = ""
        for i, image in enumerate(images):
            try:
                text = pytesseract.image_to_string(image)
                if text:
                    ocr_text += text + "\n"
            except Exception as e:
                print(f"  Page {i+1}: OCR failed - {str(e)}")
        
        if ocr_text and len(ocr_text.strip()) > 20:
            print(f"✓✓ OCR extracted {len(ocr_text)} characters")
            print("\nFirst 300 characters:")
            print("-" * 70)
            print(ocr_text[:300])
            print("-" * 70)
            return True
        else:
            print("⚠ OCR: Could not extract meaningful text")
            return False
            
    except Exception as e:
        print(f"✗ OCR error: {str(e)}")
        return False
    
    print()
    print("=" * 70)

def main():
    if len(sys.argv) < 2:
        print("\nUsage: python diagnose_pdf.py <path_to_pdf>")
        print("\nExample:")
        print("  python diagnose_pdf.py resume.pdf")
        print("  python diagnose_pdf.py C:\\uploads\\my_resume.pdf")
        print()
        return
    
    pdf_path = sys.argv[1]
    success = diagnose_pdf(pdf_path)
    
    print()
    print("=" * 70)
    print("Diagnosis Complete")
    print("=" * 70)
    print()
    
    if success:
        print("✓ Your PDF can be extracted successfully!")
        print()
        print("Next steps:")
        print("1. Try uploading it to the resume analyzer")
        print("2. If still getting errors, check the application logs")
    else:
        print("⚠ Your PDF could not be fully extracted")
        print()
        print("Solutions:")
        print("1. If PDF is text-based (selectable text):")
        print("   - Try reinstalling PyPDF2: pip install --upgrade PyPDF2")
        print()
        print("2. If PDF is image-based (scanned):")
        print("   - Install Tesseract: https://github.com/UB-Mannheim/tesseract/wiki")
        print("   - Install Poppler (Windows: choco install poppler)")
        print("   - Then run: pip install -r requirements.txt")
        print()
        print("3. If PDF is corrupted:")
        print("   - Try opening it in Adobe Reader")
        print("   - Try a different PDF viewer")
        print("   - Try scanning/re-exporting the document")
    
    print()

if __name__ == '__main__':
    main()
