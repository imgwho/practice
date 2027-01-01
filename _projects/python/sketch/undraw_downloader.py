import requests
import os
import time
import re
from bs4 import BeautifulSoup
import concurrent.futures


class UndrawDownloader:
    def __init__(self, output_dir='undraw_svgs'):
        self.base_url = 'https://undraw.co/illustrations'
        self.output_dir = output_dir
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        # 创建输出目录
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"创建目录: {self.output_dir}")
    
    def get_page_content(self, url):
        """获取网页内容"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"获取页面失败: {url}, 错误: {e}")
            return None
    
    def extract_svg_urls(self, html_content):
        """从HTML内容中提取SVG URL"""
        if not html_content:
            return []
        
        soup = BeautifulSoup(html_content, 'html.parser')
        svg_urls = []
        
        # 查找所有可能包含SVG链接的元素
        # 这里的选择器可能需要根据实际网页结构调整
        illustrations = soup.select('.illustration-item')
        if not illustrations:
            # 如果找不到特定类，尝试查找所有可能的SVG链接
            links = soup.find_all('a', href=re.compile(r'\.svg$'))
            for link in links:
                svg_urls.append(link['href'])
            
            # 也尝试查找img标签中的SVG
            imgs = soup.find_all('img', src=re.compile(r'\.svg$'))
            for img in imgs:
                svg_urls.append(img['src'])
                
            # 查找可能包含SVG的脚本数据
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string:
                    svg_matches = re.findall(r'"(https?://[^"]+\.svg)"', script.string)
                    svg_urls.extend(svg_matches)
        else:
            for item in illustrations:
                links = item.find_all('a')
                for link in links:
                    href = link.get('href')
                    if href and href.endswith('.svg'):
                        svg_urls.append(href)
        
        # 确保URL是完整的
        complete_urls = []
        for url in svg_urls:
            if url.startswith('http'):
                complete_urls.append(url)
            elif url.startswith('//'):
                complete_urls.append(f"https:{url}")
            elif url.startswith('/'):
                complete_urls.append(f"https://undraw.co{url}")
            else:
                complete_urls.append(f"https://undraw.co/{url}")
        
        return list(set(complete_urls))  # 去重
    
    def download_svg(self, url, retry=3):
        """下载单个SVG文件"""
        filename = os.path.join(self.output_dir, url.split('/')[-1])
        
        # 如果文件已存在，跳过
        if os.path.exists(filename):
            print(f"文件已存在，跳过: {filename}")
            return True
        
        for attempt in range(retry):
            try:
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                
                with open(filename, 'wb') as f:
                    f.write(response.content)
                
                print(f"下载成功: {filename}")
                return True
            except requests.exceptions.RequestException as e:
                print(f"下载失败 (尝试 {attempt+1}/{retry}): {url}, 错误: {e}")
                time.sleep(2)  # 失败后等待一段时间再重试
        
        return False
    
    def download_all_svgs(self, max_workers=5, total_pages=37):
        """下载所有SVG文件，支持分页"""
        print(f"开始从 {self.base_url} 下载SVG文件，共 {total_pages} 页...")
        
        all_svg_urls = []
        
        # 遍历所有页面
        for page in range(1, total_pages + 1):
            # 构建页面URL
            if page == 1:
                page_url = self.base_url
            else:
                page_url = f"{self.base_url}/{page}"
                
            print(f"正在处理第 {page}/{total_pages} 页: {page_url}")
            
            # 获取页面内容
            html_content = self.get_page_content(page_url)
            if not html_content:
                print(f"无法获取第 {page} 页内容，跳过此页")
                continue
            
            # 提取SVG URL
            svg_urls = self.extract_svg_urls(html_content)
            if not svg_urls:
                print(f"第 {page} 页未找到任何SVG链接，请检查网站结构是否变化")
                continue
            
            print(f"第 {page} 页找到 {len(svg_urls)} 个SVG文件")
            all_svg_urls.extend(svg_urls)
            
            # 每处理5页暂停一下，避免请求过于频繁
            if page % 5 == 0 and page < total_pages:
                print("暂停5秒，避免请求过于频繁...")
                time.sleep(5)
        
        # 去重
        all_svg_urls = list(set(all_svg_urls))
        print(f"所有页面共找到 {len(all_svg_urls)} 个唯一的SVG文件")
        
        if not all_svg_urls:
            print("未找到任何SVG文件，退出程序")
            return
        
        # 使用线程池并行下载
        print("开始下载所有SVG文件...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(self.download_svg, all_svg_urls))
        
        success_count = results.count(True)
        print(f"下载完成! 成功: {success_count}/{len(all_svg_urls)}")


def main():
    downloader = UndrawDownloader()
    # 下载所有37页的SVG文件，可以通过参数调整页数和并行下载的线程数
    downloader.download_all_svgs(max_workers=5, total_pages=37)


if __name__ == "__main__":
    main()