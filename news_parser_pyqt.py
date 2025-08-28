import sys
import json
import time
import threading
import webbrowser
from datetime import datetime
from typing import List, Dict, Optional

import requests
from bs4 import BeautifulSoup
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget,
    QPushButton, QLabel, QComboBox, QTreeWidget, QTreeWidgetItem,
    QTextEdit, QSplitter, QMessageBox, QProgressBar, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QUrl
from PyQt5.QtGui import QFont, QIcon, QDesktopServices, QTextDocument
from PyQt5.QtNetwork import QNetworkAccessManager


class NewsItem:
    def __init__(self, title: str, link: str, source: str, time_str: str = ""):
        self.title = title
        self.link = link
        self.source = source
        self.time_str = time_str
        self.timestamp = datetime.now()

    def to_dict(self) -> Dict:
        return {
            'title': self.title,
            'link': self.link,
            'source': self.source,
            'time_str': self.time_str,
            'timestamp': self.timestamp.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'NewsItem':
        item = cls(data['title'], data['link'], data['source'], data.get('time_str', ''))
        if 'timestamp' in data:
            item.timestamp = datetime.fromisoformat(data['timestamp'])
        return item


class NewsParsingThread(QThread):
    progress_update = pyqtSignal(str)
    parsing_finished = pyqtSignal(list)
    parsing_error = pyqtSignal(str)

    def __init__(self, news_sources):
        super().__init__()
        self.news_sources = news_sources

    def run(self):
        try:
            all_news = []
            for source_name, source_info in self.news_sources.items():
                self.progress_update.emit(f"Парсинг {source_name}...")
                news_items = self.parse_news_from_source(source_name, source_info)
                all_news.extend(news_items)
                time.sleep(1)  # Задержка между запросами
            
            self.parsing_finished.emit(all_news)
        except Exception as e:
            self.parsing_error.emit(str(e))

    def parse_news_from_source(self, source_name: str, source_info: Dict) -> List[NewsItem]:
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            print(f"Парсинг {source_name}...")
            response = requests.get(source_info['url'], headers=headers, timeout=10)
            print(f"Статус ответа для {source_name}: {response.status_code}")
            
            if response.status_code != 200:
                print(f"Ошибка при получении данных с {source_name}: {response.status_code}")
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Поиск заголовков
            title_elements = []
            for selector in source_info['title_selector'].split(', '):
                title_elements.extend(soup.select(selector.strip()))
            
            # Поиск ссылок
            link_elements = []
            for selector in source_info['link_selector'].split(', '):
                link_elements.extend(soup.select(selector.strip()))
            
            print(f"Найдено заголовков: {len(title_elements)}, ссылок: {len(link_elements)}")
            
            news_items = []
            
            # Создаем новости из найденных элементов
            for i in range(min(len(title_elements), len(link_elements), 10)):
                title_elem = title_elements[i]
                link_elem = link_elements[i]
                
                title = title_elem.get_text(strip=True)
                link = link_elem.get('href', '')
                
                # Обработка относительных ссылок
                if link.startswith('/'):
                    from urllib.parse import urljoin
                    link = urljoin(source_info['url'], link)
                
                if title and link:
                    news_item = NewsItem(title, link, source_name)
                    news_items.append(news_item)
            
            return news_items
            
        except Exception as e:
            print(f"Ошибка при парсинге {source_name}: {e}")
            return []


class ArticleViewerWindow(QMainWindow):
    def __init__(self, news_item: NewsItem, parent=None):
        try:
            super().__init__(parent)
            self.news_item = news_item
            self.setWindowTitle(f"Просмотр статьи - {news_item.source}")
            self.setGeometry(200, 200, 800, 600)
            
            self.setup_ui()
            self.load_article_content()
        except Exception as e:
            print(f"Ошибка в конструкторе ArticleViewerWindow: {e}")
            raise

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        
        # Заголовок статьи
        title_label = QLabel(self.news_item.title)
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setWordWrap(True)
        layout.addWidget(title_label)
        
        # URL статьи
        url_label = QLabel(f"URL: {self.news_item.link}")
        url_label.setStyleSheet("color: blue; text-decoration: underline;")
        url_label.setWordWrap(True)
        layout.addWidget(url_label)
        
        # Разделитель
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)
        
        # Текст статьи
        self.article_text = QTextEdit()
        self.article_text.setReadOnly(True)
        self.article_text.setHtml("<p style='font-size: 28px; color: #666;'>Загрузка статьи...</p>")
        # Устанавливаем шрифт для лучшей читаемости - увеличиваем в 2 раза
        font = QFont("Segoe UI", 22)
        self.article_text.setFont(font)
        # Включаем поддержку загрузки внешних ресурсов (изображений)
        self.article_text.document().setDefaultStyleSheet("img { max-width: 100%; }")
        # Настраиваем сетевой менеджер для загрузки изображений
        self.network_manager = QNetworkAccessManager()
        # Подключаем сетевой менеджер к документу для загрузки внешних ресурсов
        # QTextDocument не имеет метода setNetworkAccessManager, используем другой подход
        # Устанавливаем базовый URL для относительных ссылок
        self.article_text.document().setBaseUrl(QUrl("https://"))
        layout.addWidget(self.article_text)
        
        # Кнопка открытия в браузере
        browser_button = QPushButton("🌐 Открыть в браузере")
        browser_button.clicked.connect(self.open_in_browser)
        layout.addWidget(browser_button)

    def open_in_browser(self):
        QDesktopServices.openUrl(QUrl(self.news_item.link))

    def load_article_content(self):
        self.content_thread = ArticleContentThread(self.news_item.link)
        self.content_thread.content_loaded.connect(self.update_article_text)
        self.content_thread.start()
    
    def update_article_text(self, content):
        # Конвертируем текст в HTML для лучшего отображения
        html_content = self.convert_to_html(content)
        self.article_text.setHtml(html_content)
    
    def convert_to_html(self, text):
        """Конвертирует форматированный текст в HTML"""
        import html
        
        # Экранируем HTML символы
        text = html.escape(text)
        
        # Заменяем форматирование на HTML теги
        lines = text.split('\n')
        html_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                html_lines.append('<br>')
            elif line.startswith('📰 ') and line.endswith('.UPPER()'):
                # Главные заголовки
                title = line[4:-8]  # Убираем 📰 и .UPPER()
                html_lines.append(f'<h1 style="color: #2c3e50; font-size: 20px; font-weight: bold; margin: 0px 0 0px 0;">{title}</h1>')
            elif line.startswith('🔸 '):
                # Подзаголовки
                title = line[3:]
                html_lines.append(f'<h2 style="color: #34495e; font-size: 16px; font-weight: bold; margin: 0px 0 0px 0;">{title}</h2>')
            elif line.startswith('• '):
                # Элементы списка
                item = line[2:]
                html_lines.append(f'<li style="margin: 0px 0; line-height: 1.1;">{item}</li>')
            elif line.startswith('='):
                # Разделители - игнорируем
                continue
            elif line.startswith('-'):
                # Подчеркивания - игнорируем
                continue
            elif line.startswith('🖼️ ИЗОБРАЖЕНИЕ:'):
                # Заголовки изображений
                img_title = line[15:]  # Убираем "🖼️ ИЗОБРАЖЕНИЕ: "
                html_lines.append(f'<p style="margin: 5px 0; font-weight: bold; color: #34495e;">{img_title}</p>')
            elif line.startswith('IMG_SRC:'):
                # Ссылки на изображения
                img_src = line[8:]  # Убираем "IMG_SRC:"
                html_lines.append(f'<img src="{img_src}" style="max-width: 100%; height: auto; margin: 5px 0; border-radius: 5px;" alt="Изображение из статьи">')
            else:
                # Обычные параграфы
                if line:
                    html_lines.append(f'<p style="margin: 0px 0; line-height: 1.1; text-align: justify;">{line}</p>')
        
        # Оборачиваем списки в ul теги
        html_content = '\n'.join(html_lines)
        html_content = html_content.replace('<li', '<ul><li').replace('</li>\n<p', '</li></ul>\n<p')
        html_content = html_content.replace('</li>\n<br>', '</li></ul>\n<br>')
        html_content = html_content.replace('</li>\n</body>', '</li></ul>\n</body>')
        
        # Добавляем общие стили
        styled_html = f'''
        <div style="font-family: 'Segoe UI', Arial, sans-serif; font-size: 24px; color: #2c3e50; padding: 0px;">
            {html_content}
        </div>
        '''
        
        return styled_html


class ArticleContentThread(QThread):
    content_loaded = pyqtSignal(str)
    
    def __init__(self, url):
        super().__init__()
        self.url = url
    
    def run(self):
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            response = requests.get(self.url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Удаляем ненужные элементы
                for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
                    element.decompose()
                
                # Ищем основной контент
                content_selectors = [
                    'article', '.article', '#article',
                    '.content', '#content', '.post-content',
                    '.entry-content', '.article-content',
                    '.news-content', '.text', '.body'
                ]
                
                content_elem = None
                for selector in content_selectors:
                    content_elem = soup.select_one(selector)
                    if content_elem:
                        break
                
                if not content_elem:
                    # Fallback: используем весь body
                    content_elem = soup.find('body')
                
                if content_elem:
                    formatted_content = self.format_article_content(content_elem)
                    self.content_loaded.emit(formatted_content)
                else:
                    self.content_loaded.emit("Не удалось извлечь содержимое статьи.")
            else:
                self.content_loaded.emit(f"Ошибка загрузки: HTTP {response.status_code}")
                
        except Exception as e:
            self.content_loaded.emit(f"Ошибка при загрузке статьи: {str(e)}")
    
    def format_article_content(self, content_elem):
        """Форматирует содержимое статьи для лучшей читаемости"""
        # Список ненужных фраз и заголовков для фильтрации
        unwanted_patterns = [
            'ChArt_', 'Уровень сложности', 'Время на прочтение', 'Количество просмотров',
            'Просмотров:', 'Комментариев:', 'Лайков:', 'Поделиться:', 'Подписаться',
            'Реклама', 'Читайте также', 'Похожие статьи', 'Теги:', 'Метки:',
            'Автор:', 'Дата публикации:', 'Источник:', 'Категория:'
        ]
        
        formatted_lines = []
        
        # Обрабатываем заголовки
        for heading in content_elem.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            heading_text = heading.get_text(strip=True)
            if heading_text and not any(pattern in heading_text for pattern in unwanted_patterns):
                # Форматируем заголовки с увеличенным размером
                level = int(heading.name[1])  # h1 -> 1, h2 -> 2, etc.
                if level <= 2:
                    formatted_lines.append(f"\n{'='*50}")
                    formatted_lines.append(f"📰 {heading_text.upper()}")
                    formatted_lines.append(f"{'='*50}\n")
                else:
                    formatted_lines.append(f"\n🔸 {heading_text}")
                    formatted_lines.append("-" * min(len(heading_text) + 3, 40))
        
        # Обрабатываем изображения
        for img in content_elem.find_all('img'):
            img_src = img.get('src', '')
            img_alt = img.get('alt', 'Изображение')
            if img_src:
                # Обрабатываем относительные ссылки
                if img_src.startswith('//'):
                    img_src = 'https:' + img_src
                elif img_src.startswith('/'):
                    from urllib.parse import urljoin
                    img_src = urljoin(self.news_item.link, img_src)
                formatted_lines.append(f"\n🖼️ ИЗОБРАЖЕНИЕ: {img_alt}")
                formatted_lines.append(f"IMG_SRC:{img_src}")
                formatted_lines.append("")

        # Обрабатываем параграфы
        for paragraph in content_elem.find_all('p'):
            para_text = paragraph.get_text(strip=True)
            if para_text and len(para_text) > 20:  # Игнорируем короткие строки
                # Проверяем, не содержит ли параграф ненужную информацию
                if not any(pattern in para_text for pattern in unwanted_patterns):
                    formatted_lines.append(f"\n{para_text}")
        
        # Обрабатываем списки
        for ul in content_elem.find_all(['ul', 'ol']):
            for li in ul.find_all('li'):
                li_text = li.get_text(strip=True)
                if li_text and not any(pattern in li_text for pattern in unwanted_patterns):
                    formatted_lines.append(f"• {li_text}")
        
        # Объединяем все в читаемый текст
        content = '\n'.join(formatted_lines)
        
        # Убираем лишние пустые строки
        import re
        content = re.sub(r'\n{3,}', '\n\n', content)
        
        return content.strip() if content.strip() else "Содержимое статьи не найдено."


class NewsParserGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.news_data = []
        self.filtered_news = []
        
        # Источники новостей
        self.news_sources = {
            'Habr': {
                'url': 'https://habr.com/ru/all/',
                'title_selector': '.tm-title__link',
                'link_selector': '.tm-title__link',
                'time_selector': '.tm-article-datetime-published time'
            },
            'Ria.ru': {
                'url': 'https://ria.ru/',
                'title_selector': '.cell-list__item-title, .list-item__title',
                'link_selector': '.cell-list__item-title, .list-item__title',
                'time_selector': '.cell-list__item-date, .list-item__date'
            },
            'Lenta.ru': {
                'url': 'https://lenta.ru/',
                'title_selector': '.card-full-news__title, .news-card__title',
                'link_selector': '.card-full-news__title, .news-card__title',
                'time_selector': '.card-full-news__info-item, .news-card__time'
            },
            'Gazeta.ru': {
                'url': 'https://www.gazeta.ru/',
                'title_selector': '.b_ear-title, .news-item__title',
                'link_selector': '.b_ear-title, .news-item__title',
                'time_selector': '.b_ear-time, .news-item__time'
            }
        }
        
        self.setup_ui()
        self.load_news_from_file()
        self.filter_news()

    def setup_ui(self):
        self.setWindowTitle("Парсер новостей - PyQt5")
        self.setGeometry(100, 100, 1200, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        
        # Заголовок
        title_label = QLabel("📰 Парсер новостей")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setMaximumHeight(30)  # Ограничиваем высоту поля заголовка
        title_label.setMinimumHeight(30)
        main_layout.addWidget(title_label)
        
        # Панель управления
        control_layout = QHBoxLayout()
        
        self.update_button = QPushButton("🔄 Обновить новости")
        self.update_button.clicked.connect(self.start_parsing)
        control_layout.addWidget(self.update_button)
        
        self.save_button = QPushButton("💾 Сохранить")
        self.save_button.clicked.connect(self.save_news)
        control_layout.addWidget(self.save_button)
        
        self.clear_button = QPushButton("🗑️ Очистить")
        self.clear_button.clicked.connect(self.clear_news)
        control_layout.addWidget(self.clear_button)
        
        self.browser_button = QPushButton("🌐 Открыть в браузере")
        self.browser_button.clicked.connect(self.open_in_browser)
        control_layout.addWidget(self.browser_button)
        
        control_layout.addStretch()
        
        # Фильтр по источникам
        filter_label = QLabel("Источник:")
        control_layout.addWidget(filter_label)
        
        self.source_filter = QComboBox()
        self.source_filter.addItem("Все источники")
        for source in self.news_sources.keys():
            self.source_filter.addItem(source)
        self.source_filter.currentTextChanged.connect(self.filter_news)
        control_layout.addWidget(self.source_filter)
        
        main_layout.addLayout(control_layout)
        
        # Статус и прогресс
        status_layout = QHBoxLayout()
        
        self.status_label = QLabel("Готов к работе")
        self.status_label.setMaximumHeight(30)  # Ограничиваем высоту поля статуса
        self.status_label.setMinimumHeight(30)
        status_layout.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        status_layout.addWidget(self.progress_bar)
        
        main_layout.addLayout(status_layout)
        
        # Основная область с вертикальным разделителем
        main_splitter = QSplitter(Qt.Vertical)
        
        # Верхняя часть - список новостей
        self.news_tree = QTreeWidget()
        self.news_tree.setHeaderLabels(["Источник", "Заголовок"])
        self.news_tree.setColumnWidth(0, 100)
        # Увеличиваем шрифт списка новостей в 2 раза
        news_font = QFont("Arial", 18)
        self.news_tree.setFont(news_font)
        self.news_tree.itemDoubleClicked.connect(self.open_article_viewer)
        main_splitter.addWidget(self.news_tree)
        
        # Нижняя часть - компактная панель информации
        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(5, 2, 5, 2)  # Минимальные отступы
        
        info_title = QLabel("ℹ️ Справка")
        info_title.setFont(QFont("Arial", 9, QFont.Bold))
        info_title.setMaximumHeight(20)
        info_layout.addWidget(info_title)
        
        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMaximumHeight(80)  # Ограничиваем высоту
        self.info_text.setFont(QFont("Arial", 8))  # Уменьшаем шрифт
        self.info_text.setText(
            "🔄 Обновить - загрузка новостей • 👆 Двойной клик - просмотр • 🌐 Открыть в браузере"
        )
        info_layout.addWidget(self.info_text)
        
        main_splitter.addWidget(info_widget)
        main_splitter.setSizes([700, 100])  # Основная область большая, информация маленькая
        
        main_layout.addWidget(main_splitter)

    def start_parsing(self):
        self.update_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Неопределенный прогресс
        self.status_label.setText("Загрузка новостей...")
        
        self.parsing_thread = NewsParsingThread(self.news_sources)
        self.parsing_thread.progress_update.connect(self.update_status)
        self.parsing_thread.parsing_finished.connect(self.parsing_completed)
        self.parsing_thread.parsing_error.connect(self.parsing_error)
        self.parsing_thread.start()

    def update_status(self, message):
        self.status_label.setText(message)

    def parsing_completed(self, new_news):
        print(f"Парсинг завершен. Получено новостей: {len(new_news)}")
        
        # Добавляем новые новости к существующим
        existing_links = {item.link for item in self.news_data}
        
        added_count = 0
        for news_item in new_news:
            if news_item.link not in existing_links:
                self.news_data.append(news_item)
                added_count += 1
        
        print(f"Добавлено новых новостей: {added_count}. Всего новостей: {len(self.news_data)}")
        
        # Ограничиваем количество новостей
        if len(self.news_data) > 100:
            self.news_data = self.news_data[-100:]
        
        self.filter_news()
        
        self.update_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.status_label.setText(f"Загружено {added_count} новых новостей. Всего: {len(self.news_data)}")

    def parsing_error(self, error_message):
        self.update_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.status_label.setText(f"Ошибка: {error_message}")
        
        QMessageBox.warning(self, "Ошибка", f"Произошла ошибка при парсинге:\n{error_message}")

    def update_news_display(self):
        self.news_tree.clear()
        
        for news_item in self.filtered_news:
            item = QTreeWidgetItem([
                news_item.source,
                news_item.title
            ])
            item.setData(0, Qt.UserRole, news_item)
            self.news_tree.addTopLevelItem(item)
        
        self.news_tree.resizeColumnToContents(1)

    def filter_news(self):
        selected_source = self.source_filter.currentText()
        
        if selected_source == "Все источники":
            self.filtered_news = self.news_data.copy()
        else:
            self.filtered_news = [item for item in self.news_data if item.source == selected_source]
        
        self.update_news_display()

    def open_article_viewer(self, item):
        try:
            news_item = item.data(0, Qt.UserRole)
            if news_item:
                self.article_viewer = ArticleViewerWindow(news_item, self)
                self.article_viewer.show()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть статью: {str(e)}")
            print(f"Ошибка при открытии статьи: {e}")

    def open_in_browser(self):
        current_item = self.news_tree.currentItem()
        if current_item:
            news_item = current_item.data(0, Qt.UserRole)
            if news_item:
                QDesktopServices.openUrl(QUrl(news_item.link))
        else:
            QMessageBox.information(self, "Информация", "Пожалуйста, выберите новость для открытия.")

    def save_news(self):
        try:
            data = [item.to_dict() for item in self.news_data]
            with open('news_data.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self.status_label.setText("Новости сохранены")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Ошибка при сохранении: {str(e)}")

    def load_news_from_file(self):
        try:
            with open('news_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.news_data = [NewsItem.from_dict(item) for item in data]
            self.filter_news()
        except FileNotFoundError:
            self.news_data = []
            self.filtered_news = []
        except Exception as e:
            print(f"Ошибка при загрузке данных: {e}")
            self.news_data = []
            self.filtered_news = []

    def clear_news(self):
        reply = QMessageBox.question(
            self, "Подтверждение", 
            "Вы уверены, что хотите очистить все новости?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.news_data.clear()
            self.filtered_news.clear()
            self.update_news_display()
            self.status_label.setText("Новости очищены")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Парсер новостей")
    
    window = NewsParserGUI()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()