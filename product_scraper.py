#!/usr/bin/env python3
"""
Web Scraper for E-commerce Products
 универсальный скрипт для сбора данных о товарах с веб-сайтов электронной коммерции

Usage:
    python product_scraper.py --url "https://example.com/products" --output products.csv
"""

import argparse
import csv
import json
import random
import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup


class ProductScraper:
    """ универсальный парсер товаров """
    
    def __init__(self, url: str, delay: float = 1.0):
        self.url = url
        self.delay = delay
        self.products: List[Dict] = []
        
        # Common user agents to rotate
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        ]
    
    def _get_headers(self) -> Dict:
        """ формирование заголовков запроса """
        return {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    def _fetch_page(self, url: str) -> Optional[str]:
        """ загрузка страницы """
        try:
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def _extract_product_info(self, element) -> Optional[Dict]:
        """ извлечение информации о товаре из элемента """
        product = {}
        
        # Попытка найти название товара
        title_elem = element.find(['h2', 'h3', 'a'], class_=re.compile(r'title|name|product'))
        if title_elem:
            product['title'] = title_elem.get_text(strip=True)
        
        # Попытка найти цену
        price_elem = element.find(['span', 'div', 'p'], class_=re.compile(r'price|cost'))
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            # Извлечение числового значения цены
            price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
            if price_match:
                product['price'] = price_match.group()
        
        # Попытка найти ссылку на изображение
        img_elem = element.find('img')
        if img_elem:
            src = img_elem.get('src') or img_elem.get('data-src') or img_elem.get('data-lazy')
            if src:
                product['image_url'] = src
        
        # Попытка найти ссылку на товар
        link_elem = element.find('a')
        if link_elem and link_elem.get('href'):
            product['product_url'] = link_elem.get('href')
        
        # Попытка найти описание
        desc_elem = element.find(['p', 'div'], class_=re.compile(r'desc|summary'))
        if desc_elem:
            product['description'] = desc_elem.get_text(strip=True)
        
        return product if product.get('title') else None
    
    def _find_product_elements(self, soup: BeautifulSoup) -> List:
        """ поиск элементов товаров на странице """
        # Популярные селекторы для товаров
        selectors = [
            '.product-item',
            '.product-card',
            '.product',
            '.item-product',
            '[data-product]',
            '.goods-item',
            '.catalog-item',
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                return elements
        
        # Если стандартные селекторы не подошли, ищем по структуре
        return soup.find_all(['li', 'div'], class_=re.compile(r'product|item'))
    
    def scrape(self, max_pages: int = 1) -> List[Dict]:
        """ основной метод парсинга """
        print(f"Starting scrape: {self.url}")
        
        for page in range(1, max_pages + 1):
            # Формирование URL страницы
            page_url = self.url
            if page > 1:
                # Добавление параметра страницы (нужно адаптировать под сайт)
                separator = '&' if '?' in self.url else '?'
                page_url = f"{self.url}{separator}page={page}"
            
            print(f"Scraping page {page}/{max_pages}: {page_url}")
            
            html = self._fetch_page(page_url)
            if not html:
                continue
            
            soup = BeautifulSoup(html, 'html.parser')
            product_elements = self._find_product_elements(soup)
            
            print(f"Found {len(product_elements)} product elements")
            
            for elem in product_elements:
                product = self._extract_product_info(elem)
                if product:
                    # Абсолютные ссылки
                    if 'product_url' in product:
                        product['product_url'] = urljoin(self.url, product['product_url'])
                    if 'image_url' in product:
                        product['image_url'] = urljoin(self.url, product['image_url'])
                    
                    self.products.append(product)
            
            # Задержка между запросами
            time.sleep(self.delay)
        
        print(f"Total products scraped: {len(self.products)}")
        return self.products
    
    def save_to_csv(self, filename: str = 'products.csv'):
        """ сохранение в CSV """
        if not self.products:
            print("No products to save")
            return
        
        fieldnames = ['title', 'price', 'image_url', 'product_url', 'description']
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(self.products)
        
        print(f"Saved {len(self.products)} products to {filename}")
    
    def save_to_json(self, filename: str = 'products.json'):
        """ сохранение в JSON """
        if not self.products:
            print("No products to save")
            return
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.products, f, ensure_ascii=False, indent=2)
        
        print(f"Saved {len(self.products)} products to {filename}")


def main():
    parser = argparse.ArgumentParser(description='Web Scraper for Products')
    parser.add_argument('--url', '-u', required=True, help='URL of the products page')
    parser.add_argument('--output', '-o', default='products.csv', help='Output file')
    parser.add_argument('--format', '-f', choices=['csv', 'json'], default='csv', help='Output format')
    parser.add_argument('--pages', '-p', type=int, default=1, help='Number of pages to scrape')
    parser.add_argument('--delay', '-d', type=float, default=1.0, help='Delay between requests (seconds)')
    
    args = parser.parse_args()
    
    scraper = ProductScraper(args.url, args.delay)
    products = scraper.scrape(max_pages=args.pages)
    
    if args.format == 'json':
        scraper.save_to_json(args.output.replace('.csv', '.json'))
    else:
        scraper.save_to_csv(args.output)


if __name__ == '__main__':
    main()
