import requests
import time
import asyncio
from telegram import Bot
import logging
from concurrent.futures import ThreadPoolExecutor
import threading

# ========== CONFIGURATION ==========
TELEGRAM_BOT_TOKEN = "8547297186:AAF8TqtWqjto9xpwN1Puj2OXMRZphv6NugA"
TELEGRAM_CHAT_ID = "2832723544"

# API Configuration
API_USERNAME = "Duriancl13"
API_KEY = "eVQ4YlZLZVdCR3k4N2VqOVVEYlFFdz09"
API_BASE_URL = "https://api.durianrcs.com/out/ext_api"
PROJECT_ID = "0257"

# Countries configuration
COUNTRIES = {
    "cg": "الكونغو",
}

# ========== LOGGING ==========
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class PhoneNumberBot:
    def __init__(self):
        self.bot = Bot(token=TELEGRAM_BOT_TOKEN)
        self.requests_per_country = 10
        self.executor = ThreadPoolExecutor(max_workers=20)
        self.lock = threading.Lock()
        
    def get_phone_number(self, country_code, request_id):
        """Get phone number from API"""
        params = {
            "name": API_USERNAME,
            "ApiKey": API_KEY,
            "cuy": country_code,
            "pid": PROJECT_ID,
            "num": 1,
            "noblack": 0,
            "serial": 2,
            "secret_key": "null",
            "vip": "null"
        }
        
        try:
            start_time = time.time()
            response = requests.get(f"{API_BASE_URL}/getMobile", params=params, timeout=10)
            end_time = time.time()
            
            data = response.json()
            
            if data.get("code") == 200:
                phone_number = data.get("data")
                logger.info(f"✅ [{request_id}] تم شراء رقم من {COUNTRIES[country_code]} في {end_time-start_time:.2f} ثانية: {phone_number}")
                return phone_number
            else:
                logger.warning(f"❌ [{request_id}] فشل في شراء رقم من {COUNTRIES[country_code]}: {data.get('msg')}")
                return None
                
        except Exception as e:
            logger.error(f"🚨 [{request_id}] خطأ في الاتصال بالAPI: {e}")
            return None
    
    async def send_phone_number(self, phone_number, country_name, country_code, request_id):
        """Send phone number to Telegram channel"""
        message = f"🆕 **رقم جديد تم شراؤه**\n\n"
        message += f"📱 **الرقم:** `{phone_number}`\n"
        message += f"🌍 **البلد:** {country_name}\n"
        message += f"🏳️ **الكود:** `{country_code}`\n"
        message += f"⏰ **الوقت:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        message += f"🔢 **المشروع:** `{PROJECT_ID}`"
        
        try:
            await self.bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=message,
                parse_mode='Markdown'
            )
            logger.info(f"📤 [{request_id}] تم إرسال الرقم {phone_number} إلى التلجرام")
        except Exception as e:
            logger.error(f"🚨 [{request_id}] خطأ في إرسال الرسالة للتلجرام: {e}")
    
    async def process_single_request(self, country_code, country_name, request_id):
        """Process single request for a phone number"""
        try:
            # Get phone number using thread pool
            loop = asyncio.get_event_loop()
            phone_number = await loop.run_in_executor(
                self.executor, 
                self.get_phone_number, 
                country_code, 
                request_id
            )
            
            # If number purchased successfully, send to Telegram
            if phone_number:
                await self.send_phone_number(phone_number, country_name, country_code, request_id)
                
        except Exception as e:
            logger.error(f"🚨 [{request_id}] خطأ في معالجة الطلب: {e}")
    
    async def process_country_parallel(self, country_code, country_name):
        """Process 10 requests for a specific country in parallel"""
        logger.info(f"🚀 بدء معالجة 10 طلبات متوازية لـ {country_name}")
        
        # Create all requests at once
        tasks = []
        for i in range(self.requests_per_country):
            request_id = f"{country_code}_{i+1}"
            task = self.process_single_request(country_code, country_name, request_id)
            tasks.append(task)
        
        # Execute all requests concurrently
        await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info(f"✅ اكتملت جميع الطلبات لـ {country_name}")
    
    async def run_continuous_loop(self):
        """Run continuous loop through all countries"""
        logger.info("🎯 بدء تشغيل البوت...")
        logger.info(f"🌍 عدد الدول: {len(COUNTRIES)}")
        logger.info(f"🔢 عدد الطلبات لكل دولة: {self.requests_per_country}")
        logger.info(f"⚡ الطلبات متوازية بدون تأخير")
        
        cycle_count = 0
        
        while True:
            cycle_count += 1
            start_cycle_time = time.time()
            logger.info(f"🔄 بدء الدورة رقم {cycle_count}")
            
            # Process all countries in sequence but each country's requests in parallel
            for country_code, country_name in COUNTRIES.items():
                try:
                    await self.process_country_parallel(country_code, country_name)
                    # No delay between countries
                    
                except Exception as e:
                    logger.error(f"🚨 خطأ في معالجة الدولة {country_name}: {e}")
                    # Continue with next country even if one fails
            
            end_cycle_time = time.time()
            cycle_duration = end_cycle_time - start_cycle_time
            logger.info(f"✅ اكتملت الدورة رقم {cycle_count} في {cycle_duration:.2f} ثانية")
            # No waiting between cycles - immediate restart

async def main():
    """Main function"""
    bot = PhoneNumberBot()
    await bot.run_continuous_loop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⏹️ تم إيقاف البوت بواسطة المستخدم")
    except Exception as e:
        logger.error(f"🚨 خطأ غير متوقع: {e}")