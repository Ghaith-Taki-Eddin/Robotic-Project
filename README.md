# تشغيل RelayLab على macOS وWindows

يتعاون روبوتان داخل Webots لنقل أربعة مكعبات على دفعتين. يقرأ الروبوت الأول `carrier` لوحة الألوان ويحدّد الوجهات، وينقل الروبوت الثاني `shuttle` كل زوج من المكعبات عبر المنصة. تنتهي المهمة عند وصول المكعبات الأربعة إلى مناطقها وعودة الروبوت الأول فارغًا.

> **إذا ظهرت لك رسالة `ROS CHECK OK 8/8 | ready for Webots`** فأنت جاهز لتشغيل المحاكاة. اترك نافذة Docker مفتوحة، وافتح `worlds/relay.wbt` داخل Webots واضغط **Real-time**. انتظر ظهور `DONE 4/4` في نافذة **Console** داخل Webots.

## 1. اختر طريقة التشغيل

| الهدف | ملف العالم داخل مجلد المشروع | ما تحتاجه |
| --- | --- | --- |
| تجربة الحركة والكاميرا والالتقاط محليًا | [practice.wbt](worlds/practice.wbt) | Webots وPython فقط. يتواصل الروبوتان عبر راديو المحاكاة. |
| تشغيل المشروع مع ROS 2 Jazzy | [relay.wbt](worlds/relay.wbt) | Webots وPython وDocker Desktop. شغّل الجسر أولًا. |

فك ضغط `RelayLab_ROS2.zip` بالكامل في مجلد قابل للكتابة. ابحث عن مجلد `RelayLab` الذي يحتوي على `compose.yaml` والمجلدات `worlds` و`controllers` و`relay` و`ros2_ws`. نفّذ كل الأوامر التالية من هذا المجلد. إذا وجدت مجلدًا آخر بعد فك الضغط، تابع الدخول حتى ترى `compose.yaml`.

يعمل Webots وPython على جهازك، ويعمل ROS 2 داخل حاوية Docker. يتولّى Webots تشغيل المتحكّمين وتوفير مكتبة `controller`. لا حاجة إلى تثبيت ROS 2 على الجهاز أو تشغيل ملفات المتحكّمين يدويًا أو تثبيت `controller` عبر `pip`.

**اتبع قسم نظامك فقط، ثم انتقل إلى الخطوة 3.** إذا اخترت التجربة المحلية، تجاوز كل ما يخص Docker وWSL.

## 2أ. إعداد الماك وتشغيله

1. ثبّت [Webots R2025a](https://github.com/cyberbotics/webots/releases/tag/R2025a) من ملف `.dmg`، وانقل التطبيق إلى **Applications**. ثبّت [Python 3](https://www.python.org/downloads/macos/) إذا لم يكن متوفرًا.
2. افتح **Terminal**. إذا كان المجلد في **Downloads** مباشرةً، نفّذ الأوامر أدناه. لأي موقع آخر، اكتب `cd` متبوعة بمسافة، واسحب مجلد `RelayLab` من Finder إلى النافذة واضغط **Return** بدل سطر `cd`.

```bash
cd "$HOME/Downloads/RelayLab"
ls compose.yaml
python3 --version
python3 -c "import sys; print(sys.executable)"
```

يجب أن يظهر اسم الملف، ثم إصدار Python 3 ومسار المفسّر. احتفظ بالمسار لضبط Webots إذا احتجت إليه.

**لتشغيل ROS 2 على الماك** ثبّت [Docker Desktop لنظام macOS](https://docs.docker.com/desktop/setup/install/mac-install/). اختر **Apple silicon** لمعالجات M أو **Intel** بحسب ما يظهر في **About This Mac**. افتح Docker Desktop وانتظر تشغيل المحرّك، ثم نفّذ في Terminal نفسه.

```bash
docker compose version
docker info --format '{{.OSType}}'
docker compose up
```

يُفترض أن يطبع الأمر الثاني `linux`. اترك النافذة مفتوحة وانتقل إلى الخطوة 3.

## 2ب. إعداد ويندوز وتشغيله

1. ثبّت [Webots R2025a](https://github.com/cyberbotics/webots/releases/tag/R2025a) من ملف `webots-R2025a_setup.exe` و[Python 3 لويندوز](https://www.python.org/downloads/windows/) بإصدار 64 بت. إذا عرض مثبّت Python خيار **Add Python to PATH** ففعّله.
2. اضغط بالزر الأيمن على الملف المضغوط واختر **Extract All**. افتح المجلد الذي ترى بداخله `compose.yaml` في **File Explorer**، واكتب `powershell` في شريط العنوان واضغط **Enter**.
3. نفّذ الأوامر التالية في **PowerShell** للتأكد من المجلد والمفسّر.

```powershell
Test-Path .\compose.yaml
python --version
python -c "import sys; print(sys.executable)"
```

يجب أن يظهر `True` ثم إصدار Python 3 ومسار المفسّر. إذا لم يعمل `python`، جرّب `py -3 --version`. إذا نجح، استخدم `py -3` مكان `python` في جميع أوامر ويندوز، ومنها `py -3 -c "import sys; print(sys.executable)"`.

**لتشغيل ROS 2 على Windows 11 بنظام x64** استخدم Docker Desktop مع WSL 2 وحاويات Linux.

1. افحص WSL بالأمر `wsl --status`. إذا كان WSL غير مثبّت، افتح **PowerShell** بصلاحية المسؤول، ونفّذ `wsl --install --no-distribution` ثم أعد تشغيل الجهاز. إذا طُلب تحديث WSL فنفّذ `wsl --update`. راجع [تعليمات Microsoft](https://learn.microsoft.com/en-us/windows/wsl/install) إذا ظهرت مشكلة في التثبيت.
2. ثبّت [Docker Desktop لويندوز](https://docs.docker.com/desktop/setup/install/windows-install/) وافتحه. تأكّد من تفعيل **Use the WSL 2 based engine** في **Settings → General** إذا ظهر الخيار. انتظر حتى يعمل المحرّك.
3. افتح نافذة PowerShell عادية من مجلد `RelayLab` مجددًا، ثم نفّذ الأوامر التالية.

```powershell
docker compose version
docker info --format '{{.OSType}}'
docker compose up
```

يُفترض أن يطبع الأمر الثاني `linux`. إذا ظهر `windows`، اختر **Switch to Linux containers** من قائمة Docker Desktop وأعد المحاولة. اترك نافذة التشغيل مفتوحة.

## 3. تشغيل المحاكاة في Webots على النظامين

**عند استخدام ROS 2** قد يستغرق التشغيل الأول بعض الوقت لتنزيل الصورة `ros:jazzy-ros-base`. انتظر ظهور السطر التالي في Terminal أو PowerShell قبل فتح العالم.

```text
ROS CHECK OK 8/8 | ready for Webots
```

هذه نتيجة فحص ثماني رسائل تجريبية بين عقدتَي ROS 2. بقاء النافذة عند هذا السطر طبيعي. يبدأ اتصال الروبوتين عند تشغيل العالم.

1. افتح **Webots**. إذا تعذّر عليه العثور على Python، افتح **Preferences → General → Python command** والصق مسار المفسّر الذي طبعته في الخطوة 2، ثم أعد تحميل العالم.
2. اختر **File → Open World** وافتح `worlds/relay.wbt` لتجربة ROS 2 أو `worlds/practice.wbt` للتجربة المحلية. إذا فتحت عالم ROS قبل جاهزية Docker، اختر **Reload World** بعد ظهور رسالة الجاهزية.
3. اضغط **Real-time** لمشاهدة الحركة بالسرعة العادية، أو **Fast** لتسريعها. أبقِ عرض المشهد مفعّلًا. على الماك يمكنك استخدام **⌘+2** أو **⌘+3** على الترتيب.
4. راقب **Console** في Webots. في وضع ROS 2 يظهر `MODE ros2`، وتظهر رسالة `Webots connected` لكل روبوت في سجل Docker. في التجربة المحلية يظهر `MODE radio`.

## 4. كيف تعرف أن المهمة اكتملت؟

في المثال الافتراضي سترى في سجل `carrier` الأسطر التالية ضمن رسائل الحركة.

```text
PANEL YGRBBGYR
PLAN Y->B G->G R->Y B->R
```

تحدّد الخانات الأربع الأولى ألوان المكعبات، وتحدّد الأربع التالية وجهاتها بالترتيب. مثلًا، يعني `Y->B` أن المكعب الأصفر يذهب إلى المنطقة الزرقاء.

| أين تراقب النتيجة؟ | علامة النجاح | ماذا تعني؟ |
| --- | --- | --- |
| `shuttle.log` | `DONE \| both pairs transferred` | انتهى نقل الدفعتين عبر المنصة. |
| `carrier.log` | أربعة أسطر `CHECK` ثم `DONE 4/4` | تحقّق المراقب من مواضع المكعبات الأربعة وعاد الروبوت فارغًا. |

يتوقف زمن المحاكاة تلقائيًا بعد التحقق في العالمين المرفقين. استغرق التشغيل المسجّل على الماك مع ROS 2 نحو **132 ثانية من زمن المحاكاة**. تتغير المدة الفعلية بحسب سرعة التشغيل والجهاز.

ستجد `carrier.log` و`shuttle.log` في مجلد `RelayLab`، وملف المواضع `observation/positions.csv` وصورة البداية `observation/arena.png` في مجلد المراقبة. انسخ النتائج التي تريد الاحتفاظ بها قبل إعادة التشغيل، لأن التجربة التالية تعيد كتابة السجلات.

## 5. إعادة التشغيل والإيقاف

- **لتكرار التجربة** اترك الجسر يعمل إذا كنت تستخدم ROS 2، واختر **Reload World** في Webots ثم اضغط **Real-time** أو **Fast**. اختصار إعادة التحميل على الماك هو **⌘+Shift+R**.
- **لإنهاء التجربة المحلية** أوقف المحاكاة وأغلق العالم.
- **لإنهاء تجربة ROS 2** أوقف المحاكاة وأغلق العالم، ثم اضغط **Ctrl+C** في نافذة `docker compose up` حتى يعود سطر الأوامر. نفّذ الأمر التالي من مجلد المشروع لإزالة حاوية المشروع وشبكته. تبقى الصورة المنزّلة متاحة للمرة القادمة.

```sh
docker compose down
```

## 6. فحوص اختيارية

### متابعة ROS 2 أثناء التشغيل

افتح نافذة Terminal أو PowerShell **ثانية** داخل مجلد `RelayLab` واترك نافذة التشغيل الأولى مفتوحة. تعمل الأوامر التالية على النظامين.

```sh
docker compose ps
docker compose logs --tail 30 bridge
docker compose exec bridge bash -lc "source /opt/ros/jazzy/setup.bash && ros2 topic list"
```

ابحث عن `/relay/carrier` و`/relay/shuttle` بين المواضيع. لمشاهدة الرسائل الجديدة مباشرةً، شغّل الأمر التالي قبل بدء حركة الروبوتين. يطبع الأمر رسائل `shuttle` عند إرسالها، وقد يبقى صامتًا بين الدفعات.

```sh
docker compose exec bridge bash -lc "source /opt/ros/jazzy/setup.bash && ros2 topic echo /relay/shuttle"
```

لمراقبة الروبوت الآخر استبدل `/relay/shuttle` بـ `/relay/carrier`. اضغط **Ctrl+C** في النافذة الثانية لإنهاء المراقبة فقط.

### فحص تجربتك الأخيرة

بعد ظهور `DONE 4/4` وقبل إعادة تحميل العالم، تأكّد من وجود `observation/positions.csv` وسجلَّي الروبوتين من التجربة نفسها. انسخ السجلّين إلى مجلد المراقبة ثم شغّل أداة التحقق.

**macOS**

```bash
cp carrier.log shuttle.log observation/
python3 tools/verify_run.py observation
```

**Windows PowerShell**

```powershell
Copy-Item -Path .\carrier.log, .\shuttle.log -Destination .\observation\
python .\tools\verify_run.py .\observation
```

ابحث عن `4 empty crossings` و`two paired relays` و`4/4 in zones`. تعني هذه النتيجة أن الروبوت الأول عبر فارغًا أربع مرات، وأن المكعبات انتقلت في زوجين ووصلت إلى الوجهات الصحيحة.

### اختبار ملفات المشروع من دون فتح Webots

يشغّل الأمر الأول اختبارات المشروع، ويدقّق الثاني تسجيل ROS 2 المحفوظ في `evidence/ros2`. تخصّ هذه النتيجة البيانات المرفقة بالحزمة. لفحص تشغيلك الحالي استخدم قسم **فحص تجربتك الأخيرة** أعلاه.

**macOS**

```bash
python3 -m unittest discover -s tests -v
python3 tools/verify_run.py evidence/ros2
```

**Windows PowerShell**

```powershell
python -m unittest discover -s tests -v
python .\tools\verify_run.py .\evidence\ros2
```

## 7. حل المشكلات الشائعة

| المشكلة | ما الذي تفعله؟ |
| --- | --- |
| `no configuration file provided` أو ظهور `False` على ويندوز | افتح الطرفية في المجلد الذي يحتوي على `compose.yaml` مباشرةً، ثم أعد الأمر. |
| `docker` غير معروف أو تعذّر الاتصال بالمحرّك | افتح Docker Desktop وانتظر جاهزيته. أعد فتح الطرفية بعد التثبيت، ثم افحص `docker compose version` و`docker info`. |
| خطأ WSL أو المحاكاة الافتراضية على ويندوز | تحقّق من `wsl --status` وحدّثه بالأمر `wsl --update`. تأكّد من ظهور **Virtualization → Enabled** في **Task Manager → Performance → CPU**. |
| `port is already allocated` | افحص `docker ps`. يستخدم المشروع المنفذين المحليين `18441` و`18442`. إذا كانت نسخة أخرى من المشروع تعمل، أوقفها من نافذتها قبل بدء نسخة جديدة. |
| تظهر `ROS CHECK OK 8/8` ولا يتحرّك شيء | افتح `worlds/relay.wbt` داخل Webots واضغط **Real-time**. إن كان العالم مفتوحًا مسبقًا، أعد تحميله أولًا. |
| `Connection refused` أو `WinError 10061` أو توقف السجل عند `MODE ros2` | تحقّق من تشغيل `bridge` بالأمر `docker compose ps`. انتظر الجاهزية، ثم أعد تحميل العالم وشغّله. لا يتحوّل عالم ROS إلى الراديو تلقائيًا. |
| تعذّر تشغيل Python أو ظهر `No module named 'controller'` | اضبط **Python command** على المسار الذي طبعته في الخطوة 2. افتح العالم من Webots حتى يحمّل مكتبة المتحكّم. |
| `ros2: command not found` | انسخ أمر `docker compose exec` كاملًا من قسم متابعة ROS 2. ينفّذ الأمر تهيئة بيئة ROS داخل الحاوية. |
| فشل تدقيق التشغيل أو غاب `positions.csv` | شغّل أحد العالمين الأصليين حتى تظهر `DONE 4/4`، ثم انسخ السجلّين مجددًا قبل إعادة تحميل العالم. راجع آخر رسالة `STOP` إن ظهرت. |

## مواد مرفقة وحدود التحقق

تجد داخل الحزمة [الدليل المصوّر](media/RelayLab_ROS2_AR.pdf) و[فيديو التجربة](media/RelayLab_ROS2.mp4) و[صورة الساحة](media/RelayLab_Arena.png).

جرى تشغيل المشروع على macOS باستخدام Webots R2025a وROS 2 Jazzy. روجعت تعليمات Windows 11 بنظام x64 من دون تنفيذ المحاكاة على ويندوز.

> **للتعلّم فقط.** تنصّ الصفحة الخامسة من تعليمات المقرر على منع استخدام الذكاء الاصطناعي والمشاريع والمتحكّمات الجاهزة في إنجاز التسليم.
