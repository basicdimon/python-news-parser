#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Парсер новостей - приложение для сбора новостей с различных сайтов
Автор: AI Assistant
Версия: 1.0
"""

import requests
from bs4 import BeautifulSoup
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
from datetime import datetime
import json
import os
from urllib.parse import urljoin, urlparse
try:
    import tkinter.html as tkhtml
except ImportError:
    tkhtml = None

class NewsParser:
    def __init__(self):
        self.news_sources = {
            'Habr': {
                'url': 'https://habr.com/ru/all/',
                'title_selector': '.tm-title__link',
                'link_selector': '.tm-title__link',
                'time_selector': '.tm-article-datetime-published'
            },
            'Ria.ru': {
                'url': 'https://ria.ru/',
                'title_selector': '.list-item__title, .cell-list__item-title',
                'link_selector': '.list-item__title, .cell-list__item-title',
                'time_selector': '.list-item__date, .cell-list__item-date'
            },
            'Lenta.ru': {
                'url': 'https://lenta.ru/',
                'title_selector': '.card-mini__title, .card-full__title, h3',
                'link_selector': '.card-mini__title, .card-full__title, h3 a',
                'time_selector': '.card-mini__date, .card-full__date'
            },
            'Gazeta.ru': {
                'url': 'https://www.gazeta.ru/',
                'title_selector': '.b_ear-title, .b_material-title__link',
                'link_selector': '.b_ear-title, .b_material-title__link',
                'time_selector': '.b_ear-date, .b_material-date'
            }
        }
        self.news_data = []
        self.is_parsing = False
        
    def parse_news_from_source(self, source_name, source_config):
        """Парсинг новостей с одного источника"""
        try:
            print(f"Парсинг {source_name}...")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(source_config['url'], headers=headers, timeout=10)
            response.raise_for_status()
            print(f"Получен ответ от {source_name}, статус: {response.status_code}")
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Ищем заголовки новостей
            titles = soup.select(source_config['title_selector'])[:10]  # Берем первые 10 новостей
            links = soup.select(source_config['link_selector'])[:10]
            print(f"Найдено заголовков: {len(titles)}, ссылок: {len(links)}")
            
            news_items = []
            for i, title in enumerate(titles):
                try:
                    title_text = title.get_text(strip=True)
                    if i < len(links):
                        link = links[i].get('href', '')
                        if link and not link.startswith('http'):
                            link = urljoin(source_config['url'], link)
                    else:
                        link = ''
                    
                    news_item = {
                        'source': source_name,
                        'title': title_text,
                        'link': link,
                        'time': datetime.now().strftime('%H:%M'),
                        'date': datetime.now().strftime('%Y-%m-%d')
                    }
                    news_items.append(news_item)
                except Exception as e:
                    print(f"Ошибка при обработке новости {i}: {e}")
                    continue
                    
            return news_items
            
        except Exception as e:
            print(f"Ошибка при парсинге {source_name}: {e}")
            return []
    
    def parse_all_news(self):
        """Парсинг новостей со всех источников"""
        all_news = []
        for source_name, source_config in self.news_sources.items():
            if not self.is_parsing:
                break
            news_items = self.parse_news_from_source(source_name, source_config)
            all_news.extend(news_items)
            time.sleep(1)  # Пауза между запросами
            
        return all_news
    
    def save_news_to_file(self, filename='news_data.json'):
        """Сохранение новостей в файл"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.news_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Ошибка при сохранении: {e}")
            return False
    
    def load_news_from_file(self, filename='news_data.json'):
        """Загрузка новостей из файла"""
        try:
            if os.path.exists(filename):
                with open(filename, 'r', encoding='utf-8') as f:
                    self.news_data = json.load(f)
                return True
        except Exception as e:
            print(f"Ошибка при загрузке: {e}")
        return False

class NewsParserGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Парсер новостей v1.0")
        self.root.geometry("900x700")
        self.root.configure(bg='#f0f0f0')
        
        self.parser = NewsParser()
        self.parser.load_news_from_file()
        
        self.setup_ui()
        self.update_news_display()
        
    def setup_ui(self):
        """Создание пользовательского интерфейса"""
        # Заголовок
        title_frame = tk.Frame(self.root, bg='#2c3e50', height=60)
        title_frame.pack(fill='x', padx=5, pady=5)
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(title_frame, text="📰 Парсер новостей", 
                              font=('Arial', 18, 'bold'), 
                              fg='white', bg='#2c3e50')
        title_label.pack(expand=True)
        
        # Панель управления
        control_frame = tk.Frame(self.root, bg='#ecf0f1', height=50)
        control_frame.pack(fill='x', padx=5, pady=5)
        control_frame.pack_propagate(False)
        
        self.parse_button = tk.Button(control_frame, text="🔄 Обновить новости", 
                                     command=self.start_parsing,
                                     font=('Arial', 10, 'bold'),
                                     bg='#3498db', fg='white',
                                     relief='flat', padx=20)
        self.parse_button.pack(side='left', padx=10, pady=10)
        
        self.save_button = tk.Button(control_frame, text="💾 Сохранить", 
                                    command=self.save_news,
                                    font=('Arial', 10),
                                    bg='#27ae60', fg='white',
                                    relief='flat', padx=20)
        self.save_button.pack(side='left', padx=5, pady=10)
        
        self.clear_button = tk.Button(control_frame, text="🗑️ Очистить", 
                                     command=self.clear_news,
                                     font=('Arial', 10),
                                     bg='#e74c3c', fg='white',
                                     relief='flat', padx=20)
        self.clear_button.pack(side='left', padx=5, pady=10)
        
        # Статус
        self.status_label = tk.Label(control_frame, text="Готов к работе", 
                                    font=('Arial', 9),
                                    bg='#ecf0f1', fg='#7f8c8d')
        self.status_label.pack(side='right', padx=10, pady=10)
        
        # Фильтр по источникам
        filter_frame = tk.Frame(self.root, bg='#ecf0f1')
        filter_frame.pack(fill='x', padx=5, pady=5)
        
        tk.Label(filter_frame, text="Источник:", font=('Arial', 10), 
                bg='#ecf0f1').pack(side='left', padx=10)
        
        self.source_var = tk.StringVar(value="Все")
        self.source_combo = ttk.Combobox(filter_frame, textvariable=self.source_var,
                                        values=["Все"] + list(self.parser.news_sources.keys()),
                                        state="readonly", width=15)
        self.source_combo.pack(side='left', padx=5)
        self.source_combo.bind('<<ComboboxSelected>>', self.filter_news)
        
        # Область для отображения новостей
        news_frame = tk.Frame(self.root)
        news_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Создаем Treeview для отображения новостей
        columns = ('source', 'time', 'title')
        self.news_tree = ttk.Treeview(news_frame, columns=columns, show='headings', height=20)
        
        # Настройка колонок
        self.news_tree.heading('source', text='Источник')
        self.news_tree.heading('time', text='Время')
        self.news_tree.heading('title', text='Заголовок')
        
        self.news_tree.column('source', width=100, minwidth=80)
        self.news_tree.column('time', width=80, minwidth=60)
        self.news_tree.column('title', width=600, minwidth=400)
        
        # Скроллбар
        scrollbar = ttk.Scrollbar(news_frame, orient='vertical', command=self.news_tree.yview)
        self.news_tree.configure(yscrollcommand=scrollbar.set)
        
        self.news_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Привязка двойного клика для открытия ссылки
        self.news_tree.bind('<Double-1>', self.open_news_link)
        
        # Информационная панель
        info_frame = tk.Frame(self.root, bg='#ecf0f1', height=30)
        info_frame.pack(fill='x', padx=5, pady=5)
        info_frame.pack_propagate(False)
        
        self.info_label = tk.Label(info_frame, text="Двойной клик по новости для просмотра в приложении", 
                                  font=('Arial', 9), bg='#ecf0f1', fg='#7f8c8d')
        self.info_label.pack(side='left', padx=10, pady=5)
        
        # Кнопка для открытия в браузере
        self.browser_button = tk.Button(info_frame, text="🌐 Открыть в браузере", 
                                       command=self.open_in_browser,
                                       font=('Arial', 9),
                                       bg='#95a5a6', fg='white',
                                       relief='flat', padx=15)
        self.browser_button.pack(side='right', padx=10, pady=5)
        
    def start_parsing(self):
        """Запуск парсинга в отдельном потоке"""
        if not self.parser.is_parsing:
            self.parser.is_parsing = True
            self.parse_button.config(state='disabled', text="⏳ Парсинг...")
            self.status_label.config(text="Загрузка новостей...")
            
            thread = threading.Thread(target=self.parse_news_thread)
            thread.daemon = True
            thread.start()
    
    def parse_news_thread(self):
        """Поток для парсинга новостей"""
        try:
            new_news = self.parser.parse_all_news()
            
            # Добавляем новые новости к существующим
            for news_item in new_news:
                # Проверяем, нет ли уже такой новости
                exists = any(existing['title'] == news_item['title'] and 
                           existing['source'] == news_item['source'] 
                           for existing in self.parser.news_data)
                if not exists:
                    self.parser.news_data.insert(0, news_item)
            
            # Ограничиваем количество новостей (оставляем последние 100)
            self.parser.news_data = self.parser.news_data[:100]
            
            # Обновляем интерфейс в главном потоке
            self.root.after(0, self.parsing_completed)
            
        except Exception as e:
            self.root.after(0, lambda: self.parsing_error(str(e)))
        finally:
            self.parser.is_parsing = False
    
    def parsing_completed(self):
        """Завершение парсинга"""
        self.parse_button.config(state='normal', text="🔄 Обновить новости")
        self.status_label.config(text=f"Загружено новостей: {len(self.parser.news_data)}")
        self.update_news_display()
        
    def parsing_error(self, error_msg):
        """Обработка ошибки парсинга"""
        self.parse_button.config(state='normal', text="🔄 Обновить новости")
        self.status_label.config(text="Ошибка при загрузке новостей")
        messagebox.showerror("Ошибка", f"Не удалось загрузить новости:\n{error_msg}")
    
    def update_news_display(self):
        """Обновление отображения новостей"""
        # Очищаем текущий список
        for item in self.news_tree.get_children():
            self.news_tree.delete(item)
        
        # Фильтруем новости по выбранному источнику
        selected_source = self.source_var.get()
        filtered_news = self.parser.news_data
        
        if selected_source != "Все":
            filtered_news = [news for news in self.parser.news_data 
                           if news['source'] == selected_source]
        
        # Добавляем новости в список
        for news_item in filtered_news:
            self.news_tree.insert('', 'end', values=(
                news_item['source'],
                news_item['time'],
                news_item['title'][:100] + ('...' if len(news_item['title']) > 100 else '')
            ), tags=(news_item['link'],))
    
    def filter_news(self, event=None):
        """Фильтрация новостей по источнику"""
        self.update_news_display()
    
    def open_news_link(self, event):
        """Открытие статьи во встроенном просмотрщике"""
        selection = self.news_tree.selection()
        if selection:
            item = self.news_tree.item(selection[0])
            tags = self.news_tree.item(selection[0], 'tags')
            if tags and tags[0]:
                self.open_article_viewer(tags[0], item['values'][2])
    
    def save_news(self):
        """Сохранение новостей"""
        if self.parser.save_news_to_file():
            self.status_label.config(text="Новости сохранены")
            messagebox.showinfo("Успех", "Новости успешно сохранены в файл news_data.json")
        else:
            messagebox.showerror("Ошибка", "Не удалось сохранить новости")
    
    def clear_news(self):
        """Очистка списка новостей"""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить все новости?"):
            self.parser.news_data = []
            self.update_news_display()
            self.status_label.config(text="Новости очищены")
    
    def open_in_browser(self):
        """Открытие выбранной новости в браузере"""
        selection = self.news_tree.selection()
        if selection:
            tags = self.news_tree.item(selection[0], 'tags')
            if tags and tags[0]:
                import webbrowser
                webbrowser.open(tags[0])
        else:
            messagebox.showinfo("Информация", "Выберите новость для открытия в браузере")
    
    def open_article_viewer(self, url, title):
        """Открытие статьи во встроенном просмотрщике"""
        # Создаем новое окно для просмотра статьи
        article_window = tk.Toplevel(self.root)
        article_window.title(f"Просмотр статьи - {title[:50]}...")
        article_window.geometry("900x700")
        article_window.configure(bg='#f0f0f0')
        
        # Заголовок окна
        title_frame = tk.Frame(article_window, bg='#2c3e50', height=50)
        title_frame.pack(fill='x', padx=5, pady=5)
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(title_frame, text=title[:80] + ('...' if len(title) > 80 else ''), 
                              font=('Arial', 12, 'bold'), 
                              fg='white', bg='#2c3e50', wraplength=800)
        title_label.pack(expand=True, padx=10)
        
        # Панель управления
        control_frame = tk.Frame(article_window, bg='#ecf0f1', height=40)
        control_frame.pack(fill='x', padx=5, pady=5)
        control_frame.pack_propagate(False)
        
        url_label = tk.Label(control_frame, text=f"URL: {url}", 
                            font=('Arial', 9), bg='#ecf0f1', fg='#7f8c8d')
        url_label.pack(side='left', padx=10, pady=10)
        
        browser_btn = tk.Button(control_frame, text="🌐 Открыть в браузере", 
                               command=lambda: self.open_url_in_browser(url),
                               font=('Arial', 9),
                               bg='#3498db', fg='white',
                               relief='flat', padx=15)
        browser_btn.pack(side='right', padx=10, pady=5)
        
        # Область для содержимого статьи
        content_frame = tk.Frame(article_window)
        content_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Текстовый виджет с прокруткой для отображения содержимого
        self.article_text = scrolledtext.ScrolledText(content_frame, 
                                                     wrap=tk.WORD,
                                                     font=('Arial', 11),
                                                     bg='white',
                                                     fg='#2c3e50',
                                                     padx=15,
                                                     pady=15)
        self.article_text.pack(fill='both', expand=True)
        
        # Загружаем содержимое статьи в отдельном потоке
        self.article_text.insert('1.0', "Загрузка статьи...")
        thread = threading.Thread(target=self.load_article_content, args=(url, self.article_text))
        thread.daemon = True
        thread.start()
    
    def open_url_in_browser(self, url):
        """Открытие URL в браузере"""
        import webbrowser
        webbrowser.open(url)
    
    def load_article_content(self, url, text_widget):
        """Загрузка содержимого статьи"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Удаляем ненужные элементы
            for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
                element.decompose()
            
            # Ищем основное содержимое статьи
            content_selectors = [
                'article', '.article-body', '.content', '.post-content', 
                '.entry-content', '.article-content', '.news-content',
                '.tm-article-body', '.article__body', '.js-mediator-article'
            ]
            
            article_content = None
            for selector in content_selectors:
                article_content = soup.select_one(selector)
                if article_content:
                    break
            
            if not article_content:
                # Если не нашли специфичные селекторы, берем все параграфы
                paragraphs = soup.find_all('p')
                if paragraphs:
                    article_content = soup.new_tag('div')
                    for p in paragraphs[:20]:  # Берем первые 20 параграфов
                        article_content.append(p)
            
            if article_content:
                # Извлекаем текст и форматируем
                text_content = article_content.get_text(separator='\n\n', strip=True)
                
                # Обновляем текстовый виджет в главном потоке
                text_widget.after(0, lambda: self.update_article_text(text_widget, text_content))
            else:
                text_widget.after(0, lambda: self.update_article_text(text_widget, "Не удалось извлечь содержимое статьи. Попробуйте открыть в браузере."))
                
        except Exception as e:
            error_msg = f"Ошибка при загрузке статьи: {str(e)}\n\nПопробуйте открыть статью в браузере."
            text_widget.after(0, lambda: self.update_article_text(text_widget, error_msg))
    
    def update_article_text(self, text_widget, content):
        """Обновление содержимого текстового виджета"""
        text_widget.delete('1.0', tk.END)
        text_widget.insert('1.0', content)
        text_widget.see('1.0')

def main():
    """Главная функция"""
    root = tk.Tk()
    app = NewsParserGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()