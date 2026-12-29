<div dir="rtl">

# مهارات عزام

مهارات مجانية لـ Claude للمذاكرة، من [عزام العودة](https://azzamaloudah.com)

| المهارة | وش تسوي |
|---|---|
| **Lesson Pack** | تحوّل سلايدات الدرس أو فصل الكتاب إلى ملف PDF قصير وموثّق ومعه ملخص صوتي |
| **Lesson PDF** | نسخة Lesson Pack بدون الصوت، ملف PDF فقط |
| **Lesson Video** | تحوّل ملخص الدرس إلى فيديو مراجعة، أو فيديو يشرح المادة كاملة مثل المدرّس |

أول ما تستخدم المهارة في محادثة تعرض لك كل اللي تقدر تسويه

## الإضافة مع التحديثات

**كلود على الويب أو الكمبيوتر**

1. افتح Plugins ثم Add ثم Add marketplace
2. اكتب `AzzamAloudah/azzam-skills`
3. أضف المهارة وفعّل Sync automatically

**Claude Code**

الأوامر في القسم الإنجليزي تحت، وبعدها فعّل التحديث التلقائي من `/plugin` ثم Marketplaces

## الإضافة بملف مضغوط

حمّل الملف من [صفحة المهارات](https://azzamaloudah.com/skills/) وارفعه في كلود
الملف المضغوط ما يتحدّث تلقائيًا، لكن من الإصدار 2.0.0 المهارة تخبرك إذا نزل إصدار أحدث

## شغلك باسمك

الشغل شغلك وما ينكتب عليه إنه من إعدادي
فيه سطر صغير في آخر الملف أو آخر شاشة في الفيديو يذكر المهارة ومن بناها، وتقدر تطلب من كلود يحذفه

</div>

---

# Azzam Skills

Free study skills for Claude by [Azzam Aloudah](https://azzamaloudah.com)

| Skill | What it does |
|---|---|
| **Lesson Pack** | Turns lesson slides or a textbook chapter into a short cited PDF and an audio summary |
| **Lesson PDF** | Lesson Pack without the audio, only the PDF |
| **Lesson Video** | Turns a lesson pack into a narrated review video, or a guided explainer that teaches a whole course like a tutor |

The first time you use a skill in a chat, it lists everything it can do

## Add with updates

**Claude on the web or desktop**

1. Open Plugins, then Add, then Add marketplace
2. Enter `AzzamAloudah/azzam-skills`
3. Add the skill and turn on Sync automatically

**Claude Code**

```text
/plugin marketplace add AzzamAloudah/azzam-skills
/plugin install lesson-pack@azzam-skills
/plugin install lesson-video@azzam-skills
```

Then turn on auto-update in `/plugin`, under Marketplaces

## Add with a zip

Download it from the [skills page](https://azzamaloudah.com/skills/) and upload it in Claude
A zip does not update by itself, but from version 2.0.0 the skill tells you when a newer one is out

## Your work stays yours

What you make is yours and is never marked as prepared by me
One small line at the end of the PDF or on the closing screen of the video names the skill and who built it, and you can ask Claude to leave it out

## Publish an update

1. Edit the skill in `plugins/`
2. Run `python3 scripts/release.py --set 2.2.0 lesson-pack` with the next number and the skill name
3. Add what is new to `CHANGELOG.md`
4. Run `python3 scripts/release.py`, it checks everything and rebuilds `downloads/`
5. Commit and push to `main`, the website downloads update with it

## Licence

Apache-2.0
Built on [Study Desk](https://github.com/najikay/claude-study-desk) by Naji Kayal, see the `NOTICE` file in each skill
Not made or endorsed by Anthropic
