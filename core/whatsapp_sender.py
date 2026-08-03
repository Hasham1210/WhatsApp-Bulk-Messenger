# """
# core/whatsapp_sender.py
# ───────────────────────
# Selenium-based automation for WhatsApp Web.

# Architecture:
#   • Uses a persistent Chrome profile so the user only needs to scan the
#     QR code once. Subsequent runs will auto-login from the saved session.
#   • Navigates to the WhatsApp Web chat-URL pattern for each contact.
#   • Sends plain text, multiline messages (SHIFT+ENTER for line breaks),
#     and file attachments (images, videos, documents).
#   • Multiple CSS/XPath fallback selectors guard against WhatsApp DOM updates.

# NOTE: WhatsApp periodically updates their web-app DOM. If this module
#       stops working, update the SELECTORS dict below with the new values
#       found via browser DevTools (F12 → Inspector).
# """

# import os
# import time
# import sys

# from selenium import webdriver
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from selenium.webdriver.common.keys import Keys
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.common.exceptions import (
#     ElementClickInterceptedException,
#     NoSuchElementException,
#     StaleElementReferenceException,
#     TimeoutException,
#     WebDriverException,
# )
# from webdriver_manager.chrome import ChromeDriverManager


# class WhatsAppSender:
#     """
#     Manages a Chrome WebDriver session pointed at WhatsApp Web and
#     provides methods to send messages / attachments to individual numbers.
#     """

#     # ── CSS/XPath Selectors ────────────────────────────────────────────────────
#     SEL = {
#         "qr_canvas":    "canvas[aria-label='Scan me!']",
#         "chat_list":    "div[aria-label='Chat list']",
#         "msg_input_1":  "div[contenteditable='true'][data-tab='10']",
#         "msg_input_2":  "div[contenteditable='true'][data-tab='1']",
#         "msg_input_fb": "footer div[contenteditable='true']",
#         "send_btn_1":   "button[aria-label='Send']",
#         "send_btn_2":   "span[data-icon='send']",
#         "attach_btn_1": "span[data-icon='plus']",
#         "attach_btn_2": "div[title='Attach']",
#         "file_input":   "input[accept='*']",
#         "invalid_dlg":  "div[data-animate-modal-body='true']",
#     }

#     def __init__(self) -> None:
#         self.driver: webdriver.Chrome | None = None
#         self._wait:  WebDriverWait       | None = None


######Last version before image button working issue...
######Last version before image button working issue...
######Last version before image button working issue...
######Last version before image button working issue...
######Last version before image button working issue...
######Last version before image button working issue...
######Last version before image button working issue...
######
######
######
######


    # def init_driver(
    #     self,
    #     profile_dir: str  = "./chrome_profile",
    #     headless:    bool = False,
    # ) -> None:
    #     """
    #     Launch Chrome with a persistent user-data directory.
    #     Uses robust path resolution to ensure the .exe can always find its profile.
    #     """
    #     if getattr(sys, 'frozen', False):
    #         base_dir = os.path.dirname(sys.executable)
    #     else:
    #         base_dir = os.path.dirname(os.path.abspath(__file__))
    #         base_dir = os.path.join(base_dir, '..')

    #     abs_profile = os.path.join(base_dir, profile_dir)
    #     os.makedirs(abs_profile, exist_ok=True)

    #     opts = Options()
    #     opts.add_argument(f"--user-data-dir={abs_profile}")
    #     opts.add_argument("--profile-directory=Default")
    #     #New 2 lines added
    #     #New 2 lines added
    #     #New 2 lines added
    #     opts.add_argument("--disable-search-engine-choice-screen")
    #     opts.add_argument("--disable-first-run-ui")

    #     # Stability flags
    #     opts.add_argument("--no-sandbox")
    #     opts.add_argument("--disable-dev-shm-usage")
    #     opts.add_argument("--start-maximized")
    #     opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    #     opts.add_experimental_option("useAutomationExtension", False)

    #     try:
    #         # Automatic driver management
    #         driver_path = ChromeDriverManager().install()
    #         service = Service(driver_path)
    #         self.driver = webdriver.Chrome(service=service, options=opts)
    #         self._wait  = WebDriverWait(self.driver, 60)
    #         ## 2 lines added ..
    #         print("Browser launched. Waiting 2 seconds for window to render...")
    #         time.sleep(2)  # <--- Add this pause!
    #         self.driver.get("https://web.whatsapp.com")
    #     except Exception as exc:
    #         raise RuntimeError(f"Failed to launch Chrome. Details: {exc}")



    # def init_driver(
    #     self,
    #     profile_dir: str  = "./chrome_profile",
    #     headless:    bool = False,
    # ) -> None:
    #     """
    #     Launch Chrome with a persistent user-data directory.
    #     Uses native Selenium 4 Manager and anti-freeze debugging ports.
    #     """
    #     import sys
    #     if getattr(sys, 'frozen', False):
    #         base_dir = os.path.dirname(sys.executable)
    #     else:
    #         base_dir = os.path.dirname(os.path.abspath(__file__))
    #         base_dir = os.path.join(base_dir, '..')

    #     abs_profile = os.path.join(base_dir, profile_dir)
    #     os.makedirs(abs_profile, exist_ok=True)

    #     opts = Options()
    #     opts.add_argument(f"--user-data-dir={abs_profile}")
    #     opts.add_argument("--profile-directory=Default")

    #     # --- The Anti-Freeze & Stability Flags ---
    #     opts.add_argument("--no-sandbox")
    #     opts.add_argument("--disable-dev-shm-usage")
    #     opts.add_argument("--start-maximized")
    #     opts.add_argument("--disable-search-engine-choice-screen")
    #     opts.add_argument("--disable-first-run-ui")
    #     opts.add_argument("--disable-session-crashed-bubble") # Stops the "Restore Pages" freeze
    #     opts.add_argument("--remote-debugging-port=9222")     # Forces the code-to-browser bridge
        
    #     opts.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    #     opts.add_experimental_option("useAutomationExtension", False)

    #     try:
    #         print("DEBUG: Launching Chrome natively...")
    #         # Notice we removed ChromeDriverManager entirely! 
    #         # Modern Selenium handles this automatically.
    #         self.driver = webdriver.Chrome(options=opts)
    #         self._wait  = WebDriverWait(self.driver, 60)
            
    #         print("DEBUG: Chrome is open. Waiting 2 seconds...")
    #         time.sleep(2)
            
    #         self.driver.get("https://web.whatsapp.com")
    #         print("DEBUG: Successfully navigated to WhatsApp!")
            
    #     except Exception as exc:
    #         import traceback
    #         print("--- CRITICAL CRASH LOG ---")
    #         traceback.print_exc()
    #         raise RuntimeError(f"Failed to launch Chrome. Details: {exc}")
    

    # # ── Login ──────────────────────────────────────────────────────────────────

    # def wait_for_login(self, timeout: int = 180) -> bool:
    #     try:
    #         WebDriverWait(self.driver, timeout).until(
    #             EC.presence_of_element_located(
    #                 (By.CSS_SELECTOR, self.SEL["chat_list"])
    #             )
    #         )
    #         return True
    #     except TimeoutException:
    #         return False

    # def is_logged_in(self) -> bool:
    #     if self.driver is None:
    #         return False
    #     try:
    #         self.driver.find_element(By.CSS_SELECTOR, self.SEL["chat_list"])
    #         return True
    #     except NoSuchElementException:
    #         return False

    # # ── Sending ────────────────────────────────────────────────────────────────

    # def send_message(
    #     self,
    #     phone:      str,
    #     message:    str,
    #     attachment: str | None = None,
    # ) -> dict:
    #     try:
    #         if attachment and os.path.isfile(attachment):
    #             return self._send_with_attachment(phone, message, attachment)
    #         else:
    #             return self._send_text_only(phone, message)
    #     except Exception as exc:
    #         return {"success": False, "error": f"Unexpected error: {str(exc)[:120]}"}

    # # ── Private helpers ────────────────────────────────────────────────────────

    # def _navigate_to_chat(self, phone: str) -> bool:
    #     url = f"https://web.whatsapp.com/send?phone={phone}"
    #     self.driver.get(url)
    #     time.sleep(1.0)
    #     try:
    #         WebDriverWait(self.driver, 5).until(
    #             EC.presence_of_element_located(
    #                 (By.CSS_SELECTOR, self.SEL["invalid_dlg"])
    #             )
    #         )
    #         return False
    #     except TimeoutException:
    #         return True

    # def _get_message_box(self, timeout: int = 25):
    #     for sel_key in ("msg_input_1", "msg_input_2", "msg_input_fb"):
    #         try:
    #             return WebDriverWait(self.driver, timeout).until(
    #                 EC.element_to_be_clickable(
    #                     (By.CSS_SELECTOR, self.SEL[sel_key])
    #                 )
    #             )
    #         except TimeoutException:
    #             continue
    #     raise TimeoutException("Could not locate the message input box.")

    # def _type_message(self, box, message: str) -> None:
    #     box.click()
    #     time.sleep(0.4)
    #     lines = message.split("\n")
    #     for i, line in enumerate(lines):
    #         box.send_keys(line)
    #         if i < len(lines) - 1:
    #             box.send_keys(Keys.SHIFT, Keys.ENTER)
    #     time.sleep(0.5)

    # def _click_send(self, wait: WebDriverWait, box=None) -> None:
    #     for sel_key in ("send_btn_1", "send_btn_2"):
    #         try:
    #             btn = wait.until(
    #                 EC.element_to_be_clickable(
    #                     (By.CSS_SELECTOR, self.SEL[sel_key])
    #                 )
    #             )
    #             btn.click()
    #             return
    #         except (TimeoutException, ElementClickInterceptedException):
    #             continue
    #     if box:
    #         box.send_keys(Keys.ENTER)

    # def _send_text_only(self, phone: str, message: str) -> dict:
    #     valid = self._navigate_to_chat(phone)
    #     if not valid:
    #         return {"success": False, "error": "Invalid WhatsApp number."}
    #     wait = WebDriverWait(self.driver, 30)
    #     try:
    #         box = self._get_message_box(timeout=25)
    #     except TimeoutException:
    #         return {"success": False, "error": "Chat failed to open."}
    #     self._type_message(box, message)
    #     self._click_send(wait, box)
    #     time.sleep(1.8)
    #     return {"success": True, "error": None}

    # def _send_with_attachment(self, phone: str, message: str, attachment: str) -> dict:
    #     valid = self._navigate_to_chat(phone)
    #     if not valid:
    #         return {"success": False, "error": "Invalid WhatsApp number."}
    #     wait = WebDriverWait(self.driver, 30)
    #     try:
    #         self._get_message_box(timeout=20)
    #     except TimeoutException:
    #         return {"success": False, "error": "Chat failed to open."}
    #     time.sleep(1.2)
    #     attach_clicked = False
    #     for sel_key in ("attach_btn_1", "attach_btn_2"):
    #         try:
    #             btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, self.SEL[sel_key])))
    #             btn.click()
    #             attach_clicked = True
    #             time.sleep(0.6)
    #             break
    #         except (TimeoutException, ElementClickInterceptedException):
    #             continue
    #     if not attach_clicked:
    #         return {"success": False, "error": "Could not find attachment button."}
    #     try:
    #         file_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, self.SEL["file_input"])))
    #         file_input.send_keys(os.path.abspath(attachment))
    #     except TimeoutException:
    #         return {"success": False, "error": "File input not found."}
    #     time.sleep(3.0)
    #     if message.strip():
    #         try:
    #             caption_box = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, self.SEL["msg_input_1"])))
    #             caption_box.click()
    #             caption_box.send_keys(message)
    #             time.sleep(0.5)
    #         except:
    #             pass
    #     self._click_send(wait)
    #     time.sleep(2.5)
    #     return {"success": True, "error": None}

    # def quit(self) -> None:
    #     if self.driver:
    #         try:
    #             self.driver.quit()
    #         finally:
    #             self.driver = None
    #             self._wait = None












# """
# core/whatsapp_sender.py
# ───────────────────────
# Selenium-based automation for WhatsApp Web.
# """

# import os
# import time
# import sys

# from selenium import webdriver
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from selenium.webdriver.common.keys import Keys
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.common.exceptions import (
#     ElementClickInterceptedException,
#     NoSuchElementException,
#     StaleElementReferenceException,
#     TimeoutException,
#     WebDriverException,
# )

# class WhatsAppSender:
#     """
#     Manages a Chrome WebDriver session pointed at WhatsApp Web and
#     provides methods to send messages / attachments to individual numbers.
#     """

#     # ── CSS/XPath Selectors ────────────────────────────────────────────────────
#     SEL = {
#         "qr_canvas":    "canvas[aria-label='Scan me!']",
#         "chat_list":    "div[aria-label='Chat list']",
#         "msg_input_1":  "div[contenteditable='true'][data-tab='10']",
#         "msg_input_2":  "div[contenteditable='true'][data-tab='1']",
#         "msg_input_fb": "footer div[contenteditable='true']",
#         "send_btn_1":   "button[aria-label='Send']",
#         "send_btn_2":   "span[data-icon='send']",
#         "attach_btn_1": "span[data-icon='attach-menu-plus']", 
#         "attach_btn_2": "span[data-icon='plus']",             
#         "attach_btn_3": "div[title='Attach']",                
#         "file_input":   "input[type='file']",                 
#         "invalid_dlg":  "div[data-animate-modal-body='true']",
#     }

#     def __init__(self) -> None:
#         self.driver: webdriver.Chrome | None = None
#         self._wait:  WebDriverWait       | None = None

#     def init_driver(
#         self,
#         profile_dir: str  = "./chrome_profile",
#         headless:    bool = False,
#     ) -> None:
#         """
#         Launch Chrome with a persistent user-data directory.
#         Uses native Selenium 4 Manager and anti-freeze debugging ports.
#         """
#         import sys
#         if getattr(sys, 'frozen', False):
#             base_dir = os.path.dirname(sys.executable)
#         else:
#             base_dir = os.path.dirname(os.path.abspath(__file__))
#             base_dir = os.path.join(base_dir, '..')

#         abs_profile = os.path.join(base_dir, profile_dir)
#         os.makedirs(abs_profile, exist_ok=True)

#         opts = Options()
#         opts.add_argument(f"--user-data-dir={abs_profile}")
#         opts.add_argument("--profile-directory=Default")

#         # --- The Anti-Freeze & Stability Flags ---
#         opts.add_argument("--no-sandbox")
#         opts.add_argument("--disable-dev-shm-usage")
#         opts.add_argument("--start-maximized")
#         opts.add_argument("--disable-search-engine-choice-screen")
#         opts.add_argument("--disable-first-run-ui")
#         opts.add_argument("--disable-session-crashed-bubble") 
#         opts.add_argument("--remote-debugging-port=9222")     
        
#         opts.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
#         opts.add_experimental_option("useAutomationExtension", False)

#         try:
#             print("DEBUG: Launching Chrome natively...")
#             self.driver = webdriver.Chrome(options=opts)
#             self._wait  = WebDriverWait(self.driver, 60)
            
#             print("DEBUG: Chrome is open. Waiting 2 seconds...")
#             time.sleep(2)
            
#             self.driver.get("https://web.whatsapp.com")
#             print("DEBUG: Successfully navigated to WhatsApp!")
            
#         except Exception as exc:
#             import traceback
#             print("--- CRITICAL CRASH LOG ---")
#             traceback.print_exc()
#             raise RuntimeError(f"Failed to launch Chrome. Details: {exc}")
    
#     # ── Login ──────────────────────────────────────────────────────────────────

#     def wait_for_login(self, timeout: int = 180) -> bool:
#         try:
#             WebDriverWait(self.driver, timeout).until(
#                 EC.presence_of_element_located(
#                     (By.CSS_SELECTOR, self.SEL["chat_list"])
#                 )
#             )
#             return True
#         except TimeoutException:
#             return False

#     def is_logged_in(self) -> bool:
#         if self.driver is None:
#             return False
#         try:
#             self.driver.find_element(By.CSS_SELECTOR, self.SEL["chat_list"])
#             return True
#         except NoSuchElementException:
#             return False

#     # ── Sending ────────────────────────────────────────────────────────────────

#     def send_message(
#         self,
#         phone:      str,
#         message:    str,
#         attachment: str | None = None,
#     ) -> dict:
#         try:
#             if attachment and os.path.isfile(attachment):
#                 return self._send_with_attachment(phone, message, attachment)
#             else:
#                 return self._send_text_only(phone, message)
#         except Exception as exc:
#             return {"success": False, "error": f"Unexpected error: {str(exc)[:120]}"}

#     # ── Private helpers ────────────────────────────────────────────────────────

#     def _navigate_to_chat(self, phone: str) -> bool:
#         url = f"https://web.whatsapp.com/send?phone={phone}"
#         self.driver.get(url)
#         time.sleep(1.0)
#         try:
#             WebDriverWait(self.driver, 5).until(
#                 EC.presence_of_element_located(
#                     (By.CSS_SELECTOR, self.SEL["invalid_dlg"])
#                 )
#             )
#             return False
#         except TimeoutException:
#             return True

#     def _get_message_box(self, timeout: int = 25):
#         for sel_key in ("msg_input_1", "msg_input_2", "msg_input_fb"):
#             try:
#                 return WebDriverWait(self.driver, timeout).until(
#                     EC.element_to_be_clickable(
#                         (By.CSS_SELECTOR, self.SEL[sel_key])
#                     )
#                 )
#             except TimeoutException:
#                 continue
#         raise TimeoutException("Could not locate the message input box.")

#     def _type_message(self, box, message: str) -> None:
#         box.click()
#         time.sleep(0.4)
#         lines = message.split("\n")
#         for i, line in enumerate(lines):
#             box.send_keys(line)
#             if i < len(lines) - 1:
#                 box.send_keys(Keys.SHIFT, Keys.ENTER)
#         time.sleep(0.5)

#     def _click_send(self, wait: WebDriverWait, box=None) -> None:
#         for sel_key in ("send_btn_1", "send_btn_2"):
#             try:
#                 btn = wait.until(
#                     EC.element_to_be_clickable(
#                         (By.CSS_SELECTOR, self.SEL[sel_key])
#                     )
#                 )
#                 btn.click()
#                 return
#             except (TimeoutException, ElementClickInterceptedException):
#                 continue
#         if box:
#             box.send_keys(Keys.ENTER)

#     def _send_text_only(self, phone: str, message: str) -> dict:
#         valid = self._navigate_to_chat(phone)
#         if not valid:
#             return {"success": False, "error": "Invalid WhatsApp number."}
#         wait = WebDriverWait(self.driver, 30)
#         try:
#             box = self._get_message_box(timeout=25)
#         except TimeoutException:
#             return {"success": False, "error": "Chat failed to open."}
#         self._type_message(box, message)
#         self._click_send(wait, box)
#         time.sleep(1.8)
#         return {"success": True, "error": None}

#     def _send_with_attachment(self, phone: str, message: str, attachment: str) -> dict:
#         valid = self._navigate_to_chat(phone)
#         if not valid:
#             return {"success": False, "error": "Invalid WhatsApp number."}
            
#         wait = WebDriverWait(self.driver, 30)
#         try:
#             self._get_message_box(timeout=20)
#         except TimeoutException:
#             return {"success": False, "error": "Chat failed to open."}
            
#         time.sleep(1.5)

#         # ── 1. Click the Attach Button ────────────────────────────────────────
#         attach_clicked = False
#         for sel_key in ("attach_btn_1", "attach_btn_2", "attach_btn_3"):
#             try:
#                 btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, self.SEL[sel_key])))
#                 btn.click()
#                 attach_clicked = True
#                 time.sleep(1.0) # Give menu time to pop up
#                 break
#             except (TimeoutException, ElementClickInterceptedException):
#                 continue

#         if not attach_clicked:
#             return {"success": False, "error": "Could not find the attachment '+' button."}

#         # ── 2. Inject File into Hidden Input (USING JAVASCRIPT UNHIDE TRICK) ──
#         try:
#             # Force unhide all file inputs using JavaScript so Selenium can see them
#             self.driver.execute_script(
#                 "document.querySelectorAll(\"input[type='file']\").forEach(function(el) {"
#                 "el.style.display = 'block'; el.style.opacity = '1'; el.style.visibility = 'visible';"
#                 "});"
#             )
#             time.sleep(0.5)

#             file_inputs = self.driver.find_elements(By.CSS_SELECTOR, self.SEL["file_input"])
#             upload_success = False
            
#             for fi in file_inputs:
#                 try:
#                     fi.send_keys(os.path.abspath(attachment))
#                     upload_success = True
#                     break # Stop if successful
#                 except Exception:
#                     continue # If it rejects the file format, try the next input
                    
#             if not upload_success:
#                 return {"success": False, "error": "Failed to push file to any input tag."}
                
#         except Exception as e:
#             return {"success": False, "error": f"File input error: {e}"}

#         # Wait for the image preview screen to fully render
#         time.sleep(4.0)

#         # ── 3. Add Caption & Send in Preview Window ───────────────────────────
#         sent = False
#         if message.strip():
#             try:
#                 # Find all editable boxes and use the one visible on the preview screen
#                 boxes = self.driver.find_elements(By.CSS_SELECTOR, "div[contenteditable='true']")
#                 for box in boxes:
#                     if box.is_displayed():
#                         box.click()
#                         time.sleep(0.5)
#                         lines = message.split("\n")
#                         for i, line in enumerate(lines):
#                             box.send_keys(line)
#                             if i < len(lines) - 1:
#                                 box.send_keys(Keys.SHIFT, Keys.ENTER)
#                         time.sleep(0.5)
#                         # Send directly by hitting ENTER after typing
#                         box.send_keys(Keys.ENTER)
#                         sent = True
#                         break
#             except Exception:
#                 pass 

#         # ── 4. Fallback Send if caption wasn't typed ──────────────────────────
#         if not sent:
#             try:
#                 send_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "span[data-icon='send']")))
#                 send_btn.click()
#             except TimeoutException:
#                 webdriver.ActionChains(self.driver).send_keys(Keys.ENTER).perform()

#         time.sleep(3.5) # Give the heavy media file time to upload over Wi-Fi
#         return {"success": True, "error": None}

#     def quit(self) -> None:
#         if self.driver:
#             try:
#                 self.driver.quit()
#             finally:
#                 self.driver = None
#                 self._wait = None


import os
import time
import sys
import traceback

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)

class WhatsAppSender:
    """
    Manages a Chrome WebDriver session pointed at WhatsApp Web and
    provides methods to send messages / attachments to individual numbers.
    """

    # ── CSS/XPath Selectors ────────────────────────────────────────────────────
    SEL = {
        "qr_canvas":    "canvas[aria-label='Scan me!']",
        "chat_list":    "div[aria-label='Chat list']",
        "msg_input_1":  "div[contenteditable='true'][data-tab='10']",
        "msg_input_2":  "div[contenteditable='true'][data-tab='1']",
        "msg_input_fb": "footer div[contenteditable='true']",
        "send_btn_1":   "button[aria-label='Send']",
        "send_btn_2":   "span[data-icon='send']",
        "attach_btn_1": "span[data-icon='attach-menu-plus']",
        "attach_btn_2": "span[data-icon='plus']",
        "attach_btn_3": "div[title='Attach']",
        "file_input":   "input[type='file']",
        "invalid_dlg":  "div[data-animate-modal-body='true']",
    }

    def __init__(self) -> None:
        self.driver: webdriver.Chrome | None = None
        self._wait:  WebDriverWait       | None = None

    def init_driver(
        self,
        profile_dir: str  = "./chrome_profile",
        headless:    bool = False,
    ) -> None:
        """
        Launch Chrome with a persistent user-data directory.
        Uses native Selenium 4 Manager and anti-freeze debugging ports.
        """
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            base_dir = os.path.join(base_dir, '..')

        abs_profile = os.path.join(base_dir, profile_dir)
        os.makedirs(abs_profile, exist_ok=True)

        opts = Options()
        opts.add_argument(f"--user-data-dir={abs_profile}")
        opts.add_argument("--profile-directory=Default")

        # --- The Anti-Freeze & Stability Flags ---
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--start-maximized")
        opts.add_argument("--disable-search-engine-choice-screen")
        opts.add_argument("--disable-first-run-ui")
        opts.add_argument("--disable-session-crashed-bubble")
        opts.add_argument("--remote-debugging-port=9222")
        
        opts.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        opts.add_experimental_option("useAutomationExtension", False)

        try:
            print("DEBUG: Launching Chrome natively...")
            self.driver = webdriver.Chrome(options=opts)
            self._wait  = WebDriverWait(self.driver, 60)
            
            print("DEBUG: Chrome is open. Waiting 2 seconds...")
            time.sleep(2)
            
            self.driver.get("https://web.whatsapp.com")
            print("DEBUG: Successfully navigated to WhatsApp!")
            
        except Exception as exc:
            print("--- CRITICAL CRASH LOG ---")
            traceback.print_exc()
            raise RuntimeError(f"Failed to launch Chrome. Details: {exc}")

    # ── Login ──────────────────────────────────────────────────────────────────

    def wait_for_login(self, timeout: int = 180) -> bool:
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, self.SEL["chat_list"])
                )
            )
            return True
        except TimeoutException:
            return False

    def is_logged_in(self) -> bool:
        if self.driver is None:
            return False
        try:
            self.driver.find_element(By.CSS_SELECTOR, self.SEL["chat_list"])
            return True
        except NoSuchElementException:
            return False

    # ── Sending ────────────────────────────────────────────────────────────────

    def send_message(
        self,
        phone:      str,
        message:    str,
        attachment: str | None = None,
    ) -> dict:
        try:
            if attachment and os.path.isfile(attachment):
                return self._send_with_attachment(phone, message, attachment)
            else:
                return self._send_text_only(phone, message)
        except Exception as exc:
            return {"success": False, "error": f"Unexpected error: {str(exc)[:120]}"}

    # ── Private helpers ────────────────────────────────────────────────────────

    def _navigate_to_chat(self, phone: str) -> bool:
        url = f"https://web.whatsapp.com/send?phone={phone}"
        self.driver.get(url)
        time.sleep(1.0)
        try:
            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, self.SEL["invalid_dlg"])
                )
            )
            return False
        except TimeoutException:
            return True

    def _get_message_box(self, timeout: int = 25):
        for sel_key in ("msg_input_1", "msg_input_2", "msg_input_fb"):
            try:
                return WebDriverWait(self.driver, timeout).until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, self.SEL[sel_key])
                    )
                )
            except TimeoutException:
                continue
        raise TimeoutException("Could not locate the message input box.")

    def _type_message(self, box, message: str) -> None:
        box.click()
        time.sleep(0.4)
        lines = message.split("\n")
        for i, line in enumerate(lines):
            box.send_keys(line)
            if i < len(lines) - 1:
                box.send_keys(Keys.SHIFT, Keys.ENTER)
        time.sleep(0.5)

    def _click_send(self, wait: WebDriverWait, box=None) -> None:
        for sel_key in ("send_btn_1", "send_btn_2"):
            try:
                btn = wait.until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, self.SEL[sel_key])
                    )
                )
                btn.click()
                return
            except (TimeoutException, ElementClickInterceptedException):
                continue
        if box:
            box.send_keys(Keys.ENTER)

    def _send_text_only(self, phone: str, message: str) -> dict:
        valid = self._navigate_to_chat(phone)
        if not valid:
            return {"success": False, "error": "Invalid WhatsApp number."}
        wait = WebDriverWait(self.driver, 30)
        try:
            box = self._get_message_box(timeout=25)
        except TimeoutException:
            return {"success": False, "error": "Chat failed to open."}
        self._type_message(box, message)
        self._click_send(wait, box)
        time.sleep(1.8)
        return {"success": True, "error": None}

    def _send_with_attachment(self, phone: str, message: str, attachment: str) -> dict:
        valid = self._navigate_to_chat(phone)
        if not valid:
            return {"success": False, "error": "Invalid WhatsApp number."}
            
        wait = WebDriverWait(self.driver, 30)
        try:
            self._get_message_box(timeout=20)
        except TimeoutException:
            return {"success": False, "error": "Chat failed to open."}
            
        time.sleep(2.0) 

        # ── 1. Click the Attach Button (Aggressive JS Fallback) ───────────────
        attach_clicked = False
        attach_selectors = [
            "span[data-icon='attach-menu-plus']",
            "span[data-icon='plus']",
            "span[data-icon='clip']",
            "div[title='Attach']",
            "button[aria-label='Attach']"
        ]
        
        for sel in attach_selectors:
            try:
                btn = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, sel)))
                try:
                    btn.click()
                except Exception:
                    self.driver.execute_script("arguments[0].click();", btn)
                
                attach_clicked = True
                time.sleep(1.5) 
                break
            except Exception:
                continue

        if not attach_clicked:
            return {"success": False, "error": "Could not find the attachment '+' button."}

        # ── 2. Inject File into Hidden Input (USING JAVASCRIPT UNHIDE TRICK) ──
        try:
            self.driver.execute_script(
                "document.querySelectorAll(\"input[type='file']\").forEach(function(el) {"
                "el.style.display = 'block'; el.style.opacity = '1'; el.style.visibility = 'visible';"
                "});"
            )
            time.sleep(0.5)

            file_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            upload_success = False
            
            for fi in file_inputs:
                try:
                    fi.send_keys(os.path.abspath(attachment))
                    upload_success = True
                    break
                except Exception:
                    continue 
                    
            if not upload_success:
                return {"success": False, "error": "Failed to push file to any input tag."}
                
        except Exception as e:
            return {"success": False, "error": f"File input error: {e}"}

        # Wait for the image preview screen to fully render
        time.sleep(4.0)

        # ── 3. Add Caption & Send in Preview Window ───────────────────────────
        sent = False
        if message.strip():
            try:
                boxes = self.driver.find_elements(By.CSS_SELECTOR, "div[contenteditable='true']")
                for box in boxes:
                    if box.is_displayed():
                        box.click()
                        time.sleep(0.5)
                        lines = message.split("\n")
                        for i, line in enumerate(lines):
                            box.send_keys(line)
                            if i < len(lines) - 1:
                                box.send_keys(Keys.SHIFT, Keys.ENTER)
                        time.sleep(0.5)
                        box.send_keys(Keys.ENTER)
                        sent = True
                        break
            except Exception:
                pass 

        # ── 4. Fallback Send if caption wasn't typed ──────────────────────────
        if not sent:
            try:
                send_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "span[data-icon='send']")))
                send_btn.click()
            except TimeoutException:
                webdriver.ActionChains(self.driver).send_keys(Keys.ENTER).perform()

        time.sleep(3.5) 
        return {"success": True, "error": None}

    def quit(self) -> None:
        if self.driver:
            try:
                self.driver.quit()
            finally:
                self.driver = None
                self._wait = None