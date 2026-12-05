# شاشة PharmaPilot على جهازك

شاشة ويب بتفتح **على اللابتوب بس** (`http://localhost:8501`)، بتشوف فيها الوكيل وهو بيشتغل وبتوافق على اقتراحاته.

## التشغيل
**أسهل طريقة:** دبل كليك على `run_screen.bat`. المتصفح بيفتح لحاله.

أو من PowerShell داخل مجلد المشروع:
```powershell
.venv\Scripts\python.exe -m streamlit run app\main.py
```
للإيقاف: سكّر نافذة الأوامر، أو `Ctrl+C`.

أول مرة على جهاز جديد بس:
```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
claude --version     # Claude Code لازم يكون مثبّت ومسجّل دخول
```

## الصفحات
| الصفحة | شو فيها |
|---|---|
| Overview | الأرقام: كم اقتراح بيستنى، كم تشغيل، الإيميلات. وزر Reset للعرض |
| Ask the agent | اكتب هدف (عربي أو إنجليزي) أو اختار مثال. بتشوف كل أداة لحظة ما الوكيل يستعملها، وبعدين التقرير |
| Lab files | ملفات المختبر بـ `data/inbox`: فحص ملف ملف، أو "الفحص اليومي" مرة وحدة |
| Approvals | اختار المستخدم من اليسار. الدور الغلط بينرفض، والدور الصح بيوافق وبينفّذ مرة وحدة |
| Outbox | الإيميلات اللي طلعت من الموافقات (عرض فقط، ما في إيميل بيطلع من الجهاز) |
| Agent trace | كل خطوة عملها الوكيل: المدخلات والمخرجات والوقت |

## العقل (من القائمة اليسار)
- **Claude Code**: الحقيقي، على اشتراكك. كل سؤال بياخد 15 لـ 60 ثانية.
- **Offline rules**: بدون إنترنت، بيفحص ملفات المختبر بس (خطة احتياط).

## سيناريو تجربة (5 دقايق)
1. Ask the agent ← زر **M1 Production** ← Run. لازم يطلع: نقص Povidone 0.36 kg واقتراح طلب شراء.
2. Approvals وإنت **Sara**: اضغط Approve على طلب الشراء ← **Refused** (الدور غلط).
3. غيّر المستخدم لـ **Lina - Procurement** ← Approve ← `PO-2026-0001`.
4. Lab files ← **Run the daily check now** ← 6 اقتراحات (حوالي دقيقة لكل ملف).
5. Approvals وإنت **Sara** ← وافق على تنبيه OOS ← Outbox: الإيميل لـ `qa.manager@pharmapilot.local`.
6. Agent trace: شوف كل خطوة.

بدك تبلش من الصفر؟ Overview ← Reset the demo.
