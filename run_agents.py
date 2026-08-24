import time
from agents.stok_agent import run_stok_agent
from agents.finans_agent import run_finans_agent
from agents.mutfak_agent import run_mutfak_agent
from agents.musteri_agent import run_musteri_agent

def execute_all_agents():
    print("🤖 Otonom Agent Tarama Döngüsü Başlatıldı...\n" + "="*50)
    
    # Agent'lar sırayla çalışıp kendi bulgularını FastAPI'ye iletir
    run_stok_agent()
    time.sleep(1)
    
    run_finans_agent()
    time.sleep(1)
    
    run_mutfak_agent()
    time.sleep(1)
    
    run_musteri_agent()
    
    print("="*50 + "\n✅ Tüm agent taramaları tamamlandı!")

if __name__ == "__main__":
    execute_all_agents()
    