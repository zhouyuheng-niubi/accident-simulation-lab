#!/usr/bin/env python3
import pdfplumber
import sys
import os

def extract_pdf_text(pdf_path, output_path):
    """提取PDF文件的文本内容"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            text_content = ""
            for page_num, page in enumerate(pdf.pages):
                print(f"正在处理第 {page_num + 1} 页...")
                page_text = page.extract_text()
                if page_text:
                    text_content += f"=== 第 {page_num + 1} 页 ===\n"
                    text_content += page_text + "\n\n"
            
            # 保存提取的文本
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(text_content)
            
            print(f"PDF内容已提取并保存到: {output_path}")
            return True
            
    except Exception as e:
        print(f"提取PDF时出错: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("用法: python extract_pdf.py <PDF文件路径> <输出文本文件路径>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    output_path = sys.argv[2]
    
    if not os.path.exists(pdf_path):
        print(f"PDF文件不存在: {pdf_path}")
        sys.exit(1)
    
    extract_pdf_text(pdf_path, output_path)
