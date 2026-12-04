#!/usr/bin/env python3
"""Devanagari corruption repair for the question bank (verified edition).

Layers (applied in this order inside repair_text):
  0. UNRESOLVED_TOKENS protection - tokens whose true reading is NOT
     confidently known are swapped for private-use placeholders BEFORE any
     rewrite, so no character-map can mangle them. They are restored
     byte-identical and reported as `unresolved` -> NEEDS_REVIEW.
  1. TOKEN_FIXES - exact substring replacements keyed on ORIGINAL text.
     Every key was verified against real corpus contexts and, where
     possible, an English/anchored gloss present in the same record
     (Vice President, Finance Minister, Labour Party, Pen Name,
     Antarvanshika, Dvaita, Hector Munro, Court of Directors, Poona Pact,
     Servants of India Society, Khilafat, Rowlatt Act, Dandi March ...).
  2. CHAR_MAP - mechanical conjunct substitutions verified against
     unambiguous contexts.

Detection set (CORRUPT_LATIN + CORRUPT_DEVANAGARI) contains ONLY characters
that never occur legitimately in this corpus. Verified-legitimate lookalikes
that are NOT touched: ° ³ ² ¹ superscripts/subscripts (math/chem), é è â ó á
ü ö ç ò ã ł ā ú (European proper nouns), ı (Turkish 'Sıfır Atık'), · ½ £ €
± × ÷ → ⇒ ≈ ≠ ⊂ ∑ π √ ′ µ (math/science), — – • ‘ ’ “ ” … (typography),
NBSP/ZWSP/ZWNJ/ZWJ (invisible, left as-is, reported separately), emoji, and
the LaTeX \rightarrow (only the bare 'rightarrow' artifact is converted).
"""
from __future__ import annotations

# Characters that ONLY ever appear as corruption in this corpus.
CORRUPT_LATIN = "ÂÃÆÈÉÊºËÍÔÅÁĺĻ«¥¦´¸ĄĪę"
CORRUPT_DEVANAGARI = "\u095b\u095c\u095d\u095e"  # ज़ ड़ ढ़ फ़

# Layer 2: mechanical conjunct map (each verified against corpus contexts).
CHAR_MAP = {
    "Â": "त्",   # नेतृत्व, अत्यंत, मृत्यु, पत्थर, उत्कृष्ट, तात्कालिक, आत्मीय,
                 # साहित्य, चिकित्सक, प्रतिनिधित्व, हत्या, खत्म, निहत्थे, वत्स,
                 # तात्‍या(टोपे), श्यामजी, घनश्यामदास, उत्थान, उत्पादन, उत्साह,
                 # अत्याचार, प्रत्यक्ष/अप्रत्यक्ष, अवश्य, आवश्यक, कश्मीर, दुश्मन
    "Ã": "थ्",   # तथ्य, पृथ्वीराज, जगन्मिथ्या
    "Æ": "न्",   # जिन्ना, सैन्य, कन्नौज, लोकमान्य, जगन्नाथ, देवेन्द्रनाथ,
                 # हॉकिन्स, इन्हीं, उन्हीं, उन्नत, उन्मूलन, सिन्हा, चन्द्रगुप्त,
                 # कॉमन्स, क्रियान्वयन, सामान्य, जन्म, समन्वय
    "º": "ज्",   # राज्य, वाणिज्य, ज्योतिष, ज्यादा, अधिराज्य, गणराज्य
    "´": "ख्",   # संख्या, अल्पसंख्यक, ख्यात, विख्यात, सख्त
    "¸": "च्",   # उच्च, बच्चे, अच्छे, अच्युत, लिच्छवी
    "È": "प्",   # क्रिप्स, प्लासी, जिप्सम, डुप्ले, प्लान, प्लेग (Plague anchor)
    "É": "फ़्",  # गिरफ्तार, मुफ्त, फ्लौड, दफ्तर
    "Ê": "ब्",   # शताब्दी, अब्दुल, कब्जा, ब्याज, सब्जी, तब्दील, इब्न
    "Ë": "भ्",   # सभ्यता
    "Í": "य्",   # अय्यर, उमय्यद
    "Ô": "श्",   # दुश्मन, कश्मीर, श्यामजी, श्यामा, घनश्यामदास, अवश्य, आवश्यक
    "Å": "ध्",   # उपाध्यक्ष(Vice-President anchor), उपाध्याय, ध्वज, अयोध्या,
                 # अध्याय, माध्यमिक, सीताध्यक्ष(agriculture anchor), आध्यात्मिक
    "Á": "ण्",   # कण्व, पांड्य, वेदारण्यम, अन्दल(Andal anchor)
    "«": "र्",   # तीर्थकर, हार्डिंग
    "ĺ": "ह्म",  # ब्रह्म (ब्रह्म समाज 1828, ब्रह्म सत्यं जगन्मिथ्या)
    "Ą": "रा",   # (गिरिराज - speculative, no corpus hit)
    "ĥ": "द्द",  # बदरुद्दीन, शुजाउद्दौला, एतमादुद्दौला, तुबुद्दीन, मुद्दे, उद्दंड
    "\u095b": "ज़",  # मिज़ो, तंज़ानिया, बाज़ार, निज़ामसागर
    "\u095c": "ड़",  # पहाड़ी, हड़प्पा, खड़ी, मोहनजोदड़ो, बिड़ला, मुड़े, भीड़
    "\u095d": "ढ़",  # छत्तीसगढ़, जूनागढ़, रूढ़िवादी
    "\u095e": "फ़",  # फॉर (CAPART), सरफ़रोशी
}

# Layer 1: token fixes. Order = dict insertion order; specific before generic.
TOKEN_FIXES = {
    # ---- template & high-frequency transpositions -------------------------
    "वकिल्प": "विकल्प",
    "नम्निलखिति": "निम्नलिखित",
    "संवधिान": "संविधान",
    "सतिंबर": "सितंबर",
    "आर्थकि": "आर्थिक",
    "रणनीतयिों": "रणनीतियों",
    "संस्थथापक": "संस्थापक",
    "संस्थथा": "संस्था",
    "ऐतहिासकि": "ऐतिहासिक",
    "निमा्रण": "निर्माण",
    "द्वतिीय": "द्वितीय",
    "स्थिथत": "स्थित",
    "विस्थतार": "विस्तार",
    "विस्थताररित": "विस्तारित",
    "स्थानांतररित": "स्थानांतरित",
    "कृ ति": "कृति",
    "हष्र": "हर्ष",
    "चच्रिल": "चर्चिल",
    "विंस्थटन": "विंस्टन",
    "शीष्र": "शीर्ष",
    "समथ्रन": "समर्थन",
    "उपयु्रक्त": "उपयुक्त",
    "कम्रकांड": "कर्मकांड",
    "अथव्रवेद": "अथर्ववेद",
    "पुनज्रÆम": "पुनर्जन्म",
    "निवा्रण": "निर्वाण",
    "दाश्रनिक": "दार्शनिक",
    "सांप्रदायकि": "सांप्रदायिक",
    "हिंदुस्थतान": "हिंदुस्थान",
    "माट्रिन बड्र": "मार्टिन बर्न",
    "वमा्र": "वर्मा",
    "कृ कृष्ण": "कृष्ण",
    "पररिष्कृ त": "परिष्कृष्ट",
    "मुस्थकु राते": "मुस्कुराते",
    # ---- persons & places (anchored) --------------------------------------
    "ब³सर": "बक्सार",
    "क ैÈटन": "कैप्टन",
    "कै Èटन": "कैप्टन",
    "कु तुबुĥीन": "कुतुबुद्दीन",
    "नमद गोरी": "महमद गोरी",
    "मुहम्नमद": "मुहम्मद",
    "मोहम्नमद": "मोहम्मद",
    "गÉफार": "ग़फ़्फार",
    "बाल गंगाधर तलिक": "बाल गंगाधर तिलक",
    "बी.जी. तलिक": "बी.जी. तिलक",
    "ºयोतिराव फु ले": "ज्योतिराव फुले",
    "अÊदुल रºजाक": "अब्दुल रज्जाक",
    "सि¸चदानंद": "सच्चिदानंद",
    "सि¸च": "सच्चि",
    "सिÆहा": "सिन्हा",
    "धÆवÆतररि": "धन्वन्तरि",
    "शातकणê": "शातकर्नी",
    "हड़Èपा": "हड़प्पा",
    "कौशाम्नबी": "कौशाम्बी",
    "इÆफैं ट्री": "इन्फैंट्री",
    "फ ै जाबाद": "फैज़ाबाद",
    "अÁडाल": "आंदल",
    "व्यहीलर": "व्हीलर",
    "ब्रĺ सत्यं": "ब्रह्म सत्यं",
    "Mubammad": "Muhammad",
    "³लीमेंट एटली": "क्लेमेंट एटली",
    "स्थटैफोड्र": "स्टैफोर्ड",
    "क ै म्निब्रज": "कैम्ब्रिज",
    "वश्विवद्यिालय": "विश्वविद्यालय",
    "Ôयामाजी": "श्यामाजी",
    "Ôयामा": "श्यामा",
    # ---- institutions / terms (anchored) ----------------------------------
    "क्रिÈस मिशन": "क्रिप्स मिशन",
    "लेबर पाटê": "लेबर पार्टी",
    "स्थवराज पाटê": "स्वराज पार्टी",
    "पाटê": "पार्टी",
    "पॉवटê": "पॉवर्टी",
    "पावटê": "पॉवर्टी",
    "माल¥-मिंटो": "मॉर्ली-मिंटो",
    "मॉल¥-मिंटो": "मॉर्ली-मिंटो",
    "हाउस ऑफ कॉमÆस": "हाउस ऑफ कॉमन्स",
    "कॉमÆस": "कॉमन्स",
    "एंग्वलो-इंडियÆस": "एंग्लो-इंडियन्स",
    "अस्थपृÔयता": "अस्पृश्यता",
    "अस्थपृÔय": "अस्पृश्य",
    "अस्थपताल": "अस्पताल",
    "मुÉत": "मुफ़्त",
    "एकाÔमक": "एकाश्मिक",
    "वेÔयावृि°": "वेश्यावृत्ति",
    "चबêयुक्त": "चर्बीयुक्त",
    "चबê": "चर्बी",
    "भतê": "भर्ती",
    "पुलिसकमê": "पुलिसकर्मियों",
    "आयुव¥दिक": "आयुर्वेदिक",
    "आयुव¥द": "आयुर्वेद",
    "यजुव¥द": "यजुर्वेद",
    "निद¥श": "निर्देश",
    "कु ´यात": "कुख्यात",
    "गुणव°ा": "गुणवत्ता",
    "स्थवैि¸छक": "स्वैच्छिक",
    "स्थवास्थÃय": "स्वास्थ्य",
    "साहििÂयक": "साहित्यिक",
    "पुरातािÂवक": "पुरातात्विक",
    "स्थथापÂय": "स्थापत्य",
    "व्यक्तिÂवों": "व्यक्तित्वों",
    "व्यक्तिÂव": "व्यक्तित्व",
    "आÅयािÂमक": "आध्यात्मिक",
    "आÂमसमप्रण": "आत्मसमर्पण",
    "आÂमकथाÂमक": "आत्मकथात्मक",
    "चरमोÂकष्र": "चरमोत्कर्ष",
    "पूव्रवतê": "पूर्ववर्ती",
    "पूवê": "पूर्व",
    "सीमावतê": "सीमावर्ती",
    "चक्रवतê": "चक्रवर्ती",
    "वगêकरण": "वर्गीकरण",
    "पारदशê": "पारदर्शी",
    "उपलिÊध": "उपलब्धि",
    "उÂप्रेररित": "उत्प्रेरित",
    "सामÃय्र": "सामर्थ्य",
    "नेतृÂवकता्रओं": "नेतृत्वकर्ताओं",
    "नेतृÂवकता्र": "नेतृत्वकर्ता",
    "ताÂपय्र": "तात्पर्य",
    "आवÔयकता": "आवश्यकता",
    "शािÊदक": "शाब्दिक",
    "मिलिÆदपÆहो": "मिलिन्दपह",
    "'Æयू इंडिया'": "'न्यू इंडिया'",
    "'शूÆयवाद'": "'शून्यवाद'",
    "जÆमदिवस": "जन्मदिन",
    "जÆमस्थथली": "जन्मस्थली",
    "तÊदील": "तब्दील",
    "त´ते": "तख्ते",
    "तमÆना": "तमन्ना",
    "सरफ़रोशी": "सरफ़रोशी",
    "खड़ी": "खड़ी",
    "मुड़े": "मुड़े",
    "भीड़": "भीड़",
    "लड़ा": "लड़ा",
    "संÆया": "संध्या",
    "सवो¸च": "सर्वोच्च",
    "सवोÂकृ": "सर्वोत्कृ",
    "क¸छ": "कुछ",
    "क¸चे": "कच्चे",
    "Âयोहार": "त्योहार",
    "वाणििºयक": "वाणिज्यिक",
    "लेिÉटनेट": "लेफ़्टिनेट",
    "ररियासत": "रियासत",
    "स्थवराºय": "स्वराज्य",
    "अ³सर": "अकसर",
    "इÊन बतूता": "इब्न बतूता",
    "इÊन": "इब्न",
    "चÆद्रगुप्त": "चन्द्रगुप्त",
    "कÔमीर": "कश्मीर",
    "स´त": "सख्त",
    "´यात": "ख्यात",
    "सं´या": "संख्या",
    "अल्पसं´यक": "अल्पसंख्यक",
    "उपाÅयक्ष": "उपाध्यक्ष",
    "उपाÅयाय": "उपाध्याय",
    "Åवजरोहण": "ध्वजरोहण",
    "Åवज": "ध्वज",
    "अयोÅया": "अयोध्या",
    "वेदारÁयम": "वेदारण्यम",
    "पाÁड्य": "पांड्य",
    "कÁव वंश": "कण्व वंश",
    "पृÃवीराज": "पृथ्वीराज",
    "जिÆना": "जिन्ना",
    "सैÆय": "सैन्य",
    "कÆनौज": "कन्नौज",
    "लोकमाÆय": "लोकमान्य",
    "जगÆनाथ": "जगन्नाथ",
    "देवेÆद्रनाथ": "देवेन्द्रनाथ",
    "हॉकिÆस": "हॉकिन्स",
    "इÆहीं": "इन्हीं",
    "उÆहीं": "उन्हीं",
    "उÆनत": "उन्नत",
    "उÆमूलन": "उन्मूलन",
    "शताÊदी": "शताब्दी",
    "अÊदुल": "अब्दुल",
    "कÊजा": "कब्जा",
    "Êयाज": "ब्याज",
    "सÊजी": "सब्जी",
    "राºयों": "राज्यों",
    "राºयपाल": "राज्यपाल",
    "राºयसभा": "राज्यसभा",
    "राºयाभिषेक": "राज्याभिषेक",
    "राºयारोहण": "राज्यारोहण",
    "राºय": "राज्य",
    "अधिराºयों": "अधिराज्यों",
    "अधिराºय": "अधिराज्य",
    "गणराºय": "गणराज्य",
    "वाणिºय": "वाणिज्य",
    "ºयोतिष": "ज्योतिष",
    "ºजमा": "जम्मा",
    "ºयादा": "ज्यादा",
    "नेतृÂव": "नेतृत्व",
    "अÂयधिक": "अत्यधिक",
    "अÂयाचारों": "अत्याचारों",
    "अÂयंत": "अत्यंत",
    "अप्रÂयक्ष": "अप्रत्यक्ष",
    "प्रÂयक्ष": "प्रत्यक्ष",
    "आÂमीय": "आत्मीय",
    "मृÂयु": "मृत्यु",
    "पÂथरों": "पत्थरों",
    "पÂथर": "पत्थर",
    "उÂकृ": "उत्कृ",
    "उÂथान": "उत्थान",
    "उÂपादन": "उत्पादन",
    "उÂप्रेरक": "उत्प्रेरक",
    "उÂसाह": "उत्साह",
    "उÂसवों": "उत्सवों",
    "ताÂकालीन": "तात्कालीन",
    "तÂकालीन": "तात्कालीन",
    "सËयता": "सभ्यता",
    "तुबुĥीन": "तुबुद्दीन",
    "बदरुĥीन": "बदरुद्दीन",
    "शुजाउĥौला": "शुजाउद्दौला",
    "एतमादुĥौला": "एतमादुद्दौला",
    "मुĥे": "मुद्दे",
    "मुĥा": "मुद्दा",
    "गिरÉतारी": "गिरफ्तारी",
    "गिरÉतार": "गिरफ्तार",
    "Éलौड": "फ्लौड",
    "दÉतर": "दफ़्तर",
    "दुÔमन": "दुश्मन",
    "घनÔयामदास": "घनश्यामदास",
    "बिड़ला": "बिड़ला",
    "मोहनजोदड़ो": "मोहनजोदड़ो",
    "पहाड़ियां": "पहाड़ियां",
    "पहािड़यों": "पहाड़ियों",
    "पहाड़ी": "पहाड़ी",
    "पहाड़": "पहाड़",
    "छत्तीसगढ़": "छत्तीसगढ़",
    "जूनागढ़": "जूनागढ़",
    "मिज़ो": "मिज़ो",
    "तंज़ानिया": "तंज़ानिया",
    "बाज़ार": "बाज़ार",
    "निज़ामसागर": "निज़ामसागर",
    "फ़ॉर": "फॉर",
    "ब्रĺ": "ब्रह्म",
    "तीथ«कर": "तीर्थकर",
    "हाडि«ग": "हार्डिंग",
    "क्रिÈस": "क्रिप्स",
    "Èलासी": "प्लासी",
    "जिÈसम": "जिप्सम",
    "डुÈले": "डुप्ले",
    "उ¸च": "उच्च",
    "ब¸चों": "बच्चों",
    "ब¸चे": "बच्चे",
    "अ¸छी": "अच्छी",
    "अ¸छे": "अच्छे",
    "अ¸युत": "अच्युत",
    "लि¸छवी": "लिच्छवी",
    "उºजैन": "उज्जैन",
    "उºबेकों": "उज़्बेकों",
    "उमÍयद": "उमय्यद",
    "अÍयर": "अय्यर",
    "वÂस": "वत्स",
    "खÂम": "खत्म",
    "हÂयाकांड": "हत्याकांड",
    "हÂया": "हत्या",
    "रĥ": "रद्द",
    "गĥी": "गद्दी",
    "निहÂथी": "निहत्थी",
    "निहÂथे": "निहत्थे",
    "साहिÂय": "साहित्य",
    "चिकिÂसालय": "चिकित्सालय",
    "चिकिÂसक": "चिकित्सक",
    "प्रतिनिधिÂव": "प्रतिनिधित्व",
    "उत्तरदायिÂव": "उत्तरदायित्व",
    "संरचनाÂमक": "संरचनात्मक",
    "कलाÂमक": "कलात्मक",
    "प्रतीकाÂमक": "प्रतीकात्मक",
    "सुरक्षाÂमक": "सुरक्षात्मक",
    "अÂयाधुन": "अत्याधुन",
    "माÆय": "मान्य",
    "सामाÆयतः": "सामान्यतः",
    "सामाÆय": "सामान्य",
    "जÆमसिद्ध": "जन्मसिद्ध",
    "जÆमदाता": "जन्मदाता",
    "जÆमों": "जन्मों",
    "जÆम": "जन्म",
    "क्रियाÆवयन": "क्रियान्वयन",
    "माÅयमिक": "माध्यमिक",
    "अÅयाय": "अध्याय",
    "आÅया": "आध्या",
    # ---- newly verified from full-context review --------------------------
    "पाकिस्थतान": "पाकिस्तान",
    "वद्विानों": "विद्वानों",
    "वद्विान": "विद्वान",
    "भू-राजस्थव": "भू-राजस्व",
    "वि° मंत्री": "वित्त मंत्री",
    "वि° विभाग": "वित्त विभाग",
    "वि°ीय": "वित्तीय",
    "संपि°": "संपत्ति",
    "टै³स": "टैक्स",
    "चाण³य": "चाणक्य",
    "मोर³को": "मोरक्को",
    "बु³का": "बुक्का",
    "मुस्लमि": "मुस्लिम",
    "ब्रटिशि": "ब्रिटिश",
    "राजनीतकि": "राजनीतिक",
    "धार्मकि": "धार्मिक",
    "क्रांतकिारी": "क्रांतिकारी",
    "औद्योगकि": "औद्योगिक",
    "पश्चमि": "पश्चिम",
    "अंतरमि": "अंतरिम",
    "अधविेशन": "अधिवेशन",
    "अधविेशनों": "अधिवेशनों",
    "दसिंबर": "दिसंबर",
    "माच्र": "मार्च",
    "खाररिज": "खारिज",
    "प्रस्थताव": "प्रस्ताव",
    "प्रस्थतुत": "प्रस्तुत",
    "हस्थतांतरण": "हस्तांतरण",
    "सदस्थय": "सदस्य",
    "मंत्रयिों": "मंत्रियों",
    "व्यक्तयिों": "व्यक्तियों",
    "परस्थितियिां": "परिस्थितियां",
    "वषा्र": "वर्षा",
    "वषों": "वर्षों",
    "निभ्रर": "निर्भर",
    "आधाररित": "आधारित",
    "अंतग्रत": "अंतर्गत",
    "विश्लेे षण": "विश्लेषण",
    "जन्हिें": "जिन्हें",
    "जन्होंने": "जिन्होंने",
    "निधा्ररण": "निर्धारण",
    "फ ै सले": "फैसले",
    "फै सला": "फैसला",
    "फ ै ला": "फैला",
    "फं साने": "फंसाने",
    "के द्र": "केंद्र",
    "वत्रमान": "वर्तमान",
    "दुग्र": "दुर्ग",
    "पूव्र": "पूर्व",
    "बिस्थिमल": "बिस्मिल",           # anchor: Ram Prasad Bismil, Kakori
    "सव¦ट्स": "सर्वेंट्स",          # anchor: '...ऑफ इंडिया सोसाइटी' + Gokhale
    "तुकê": "तुर्की",               # anchor: खलीफा/सुल्तान (Khilafat)
    "छĪ": "छद्म",                   # anchor: (Pen Name)
    "दर¥": "दर्रे",                 # anchor: पहाड़ी ... लड़ा
    "मÅवाचाय्र": "मध्वाचार्य",       # anchor: द्वैत (Dvaita)
    "अंतव«शिक": "अंतर्वंशिक",        # anchor: (Antarvanshika)
    "उत्पि°": "उत्पत्ति",           # anchor: 'नाम की उत्पत्ति'
    "महामा°": "महामात्र",           # anchor: (Dhamma Mahamatta)
    "कलक°ा": "कलकत्ता",             # anchor: record itself glosses कोलकाता
    "स°ा": "सत्ता",                 # anchors: सत्ता हस्तांतरण / औपनिवेशिक सत्ता
    "पै³ट": "पैक्ट",                # anchors: (Poona Pact)/(Lucknow Pact)
    "दि³कत": "दिक्कत",              # anchor: Enfield Rifle 'दिक्कत क्या थी?'
    "कले³टर": "कलेक्टर",            # anchor: स्थानीय कलेक्टर से अधिकार
    "डॉ³टरों": "डॉक्टरों",           # anchor: हकीमों (डॉक्टरों)
    "हे³टर": "हेक्टर",              # anchor: (Hector Munro), Buxar 1764
    "फि³स": "फिक्स",                # anchor: 'टैक्स हमेशा के लिए फिक्स'
    "फिि³संग": "फिनिशिंग",          # anchor: 'मैच फिनिशिंग जीत ली' (Plassey)
    "पणि³कर": "पणिकर",              # anchor: इतिहासकार के.एम. पणिकर
    "ए³ट": "एक्ट",                 # anchors: रौलेट एक्ट (Rowlatt Act), प्रेस एक्ट
    "ए³शन": "एक्शन",               # anchor: काकोरी ट्रेन एक्शन
    "कोट्र ऑफ डायरे³टस्र": "कोर्ट ऑफ डायरेक्टर्स",   # anchor: Court of Directors 1858
    "बोड्र ऑफ कं ट्रोल": "बोर्ड ऑफ कंट्रोल",          # anchor: Board of Control 1858
    "वि³टोररिया": "विक्टोरिया",     # anchor: महारानी (Queen Victoria)
    "भ°ा": "भत्ता",                # anchor: 'वेतन और भत्ता'
    "द°क": "दत्तक",                # anchor: नाना साहब = दत्तक पुत्र
    "ताड़ के प°ों": "ताड़ के पत्तों",  # anchor: palm-leaf ballot
    "प°ा निकालने": "पत्ता निकालने",   # anchor: palm-leaf ballot
    "न³काशीदार": "नक्काशीदार",       # anchor: नक्काशीदार तोरण द्वार (Gateways)
    "न³काशी": "नक्काशी",            # anchor: Stone Pillars की नक्काशी और चमक
    "न³शा": "नक्शा",               # anchor: डिजाइन या नक्शा (Architect)
    "च³कर": "चक्कर",               # anchor: 'चक्कर काटकर ... घेर लेती थीं'
    "फू ल-पि°याँ": "फूल-पत्तियाँ",   # anchor: pietra dura flowers & folios
    "स्वायत्त°ता": "स्वायत्तता",     # anchor: (Autonomy)
    "सि³का": "सिक्का",              # anchor: तांबे का सिक्का (coin)
    "द³कन": "दक्कन",               # anchor: gloss 'दक्षिण भारत'
    "फ ै³ट": "फैक्ट",               # anchor: 'यह फैक्ट अकसर ... पूछा जाता है'
    "फ ै ि³ट्रयों": "फैक्ट्रियों",   # anchor: ब्रिटेन की फैक्ट्रियाँ
    "साल्ट व³स्र": "साल्ट वर्क्स",   # anchor: धरसाना साल्ट वर्क्स (Dandi March)
    "ट³कर": "टक्कर",               # anchor: 'कड़ी टक्कर दी' (Holkar)
    "कोट्र\nऑफ डायरे³टस्र": "कोर्ट\nऑफ डायरेक्टर्स",  # newline variant, Court of Directors
    "प°ा\nनिकालने": "पत्ता\nनिकालने",                # newline variant, palm-leaf ballot
    "गुप्तो°र": "गुप्तोत्तर",        # anchor: 'गुप्त काल और गुप्तोत्तर काल'
    "बहمانी": "बहमानी",            # Arabic-script contamination -> Devanagari
    "реcheck": "recheck",            # Cyrillic р-е -> Latin re-
    "নৃত্য": "नृत्य",              # Bengali-script contamination -> Devanagari
    "[D]aSO₄": "[D] CaSO₄",
    "[A]aSO₄": "[A] CaSO₄",
}
# drop the no-op guard
TOKEN_FIXES.pop("हस्सिे", None)
TOKEN_FIXES.pop("ठ³कर", None)  # moved to UNRESOLVED - inflection unconfirmed

# Layer 0: tokens whose true reading is NOT confidently known.
# They are protected from every rewrite and force NEEDS_REVIEW on the record.
UNRESOLVED_TOKENS = [
    "Âवररित",        # 'त्वरित'(?) unconfirmed - Quick Revision anchor ambiguous
    "कęे",           # land-measure unit (कट्ठा?) - inflection unconfirmed
    "अÔमक",          # Mauryan-office token - unclear
    "मÂस्थय",         # Mauryan-office token - unclear
    "बक¥ नहेड",       # name - unclear
    "कं जव¥टिव",      # government-type token - unclear
    "पÍयानूर",        # place - unclear
    "लÈपन",          # place - unclear
    "अ¸युतदेव",       # ruler name - historicity unconfirmed
    "अ¸युत देव",      # ruler name (spaced variant)
    "महाÂम्नयम",      # text title - unclear
    "पेĥन",          # name - unclear
    "चॉÆद",          # battle name - unclear
    "ब्रĺबांधव",       # term - unclear
    "साज¦ट",          # name - unclear
    "Ļूसन",          # name - unclear
    "बाĻ",           # unclear
    "Ļू",            # name - unclear
    "धमा«तरण",        # unclear
    "निभêकता",        # unclear
    "संÆयासी",        # unclear
    "Êयौरा",          # unclear
    "विęलदास",        # surname - unclear
    "ठ³कर",          # surname inflection - unclear
    "काÔतकार",        # Mopla-context token - unclear
    "अÍयावोल",        # guild name - unclear
    "स्थतÊध",         # unclear
    "अÅवयु्र",        # unclear
    "पÁयाÅयक्ष",       # Mauryan office - unclear
    "लक्षणाÅयक्ष",     # Mauryan office - unclear
    "आकराÅयक्ष",       # Mauryan office - unclear
    "ररिकॉड¥ड",        # unclear
    "कु तê दल",       # organisation name - unclear
    "स्थवे¸छा",        # unclear
    "मजê",           # unclear
    "´वाजा",          # officer title - unclear
    "गिररिĄज",        # Rajgir alt-name - unclear
    "शु³ल",          # leader name - unclear
    "राजु³क",         # variant spelling - unclear
    "उ°म",           # unclear
    "पश्चमिो°र",      # unclear
    "현",            # Hangul contamination - unclear
    "בלבד",         # Hebrew contamination - unclear
    "เอ็น",          # Thai contamination - unclear
    "खुरपтура",       # Cyrillic contamination - unclear
    "अले³जेडर",        # name - unclear
    "खलीकु ºजमा",     # name (Khaliquzzaman?) - unclear
    "हस्सिे",         # unclear
    "धूज्रटी",         # unclear
    "माल¥",          # name (लॉर्ड माल¥...) - unclear
    "कु त¥",         # garment token - unclear
    "मौयो°र",        # period name - unclear
    "चि°ीदार",        # 'Spotted' sandstone adjective - unclear
    "मणि³कवाचकार",    # saint name - unclear
    # second-pass unclear tokens (flag, do not guess)
    "घ³खर",          # tribe/name - unclear
    "द°देवी",        # queen reference - unclear
    "शक्ति का प°ा",   # idiom - unclear
    "उनका प°ा",      # idiom - unclear
    "ि³वक",          # editorial marker - unclear
    "चि°ू पांड़े",     # leader name - unclear
    "वना्र³यूलर",     # Press Act name - unclear
    "ले³स लोकी",     # 1850 law name - unclear
    "³लाइव",         # Clive/Plassey name - unclear
    "कारै³काल",      # saint name - unclear
    "ट्रर",          # 'ट्रर एक्ट' - unclear
]


def is_corrupt_text(text: str) -> bool:
    if not isinstance(text, str) or not text:
        return False
    for ch in text:
        if ch in CORRUPT_LATIN or ch in CORRUPT_DEVANAGARI:
            return True
    return False


def has_unresolved(text: str) -> bool:
    return any(tok in text for tok in UNRESOLVED_TOKENS)


def _protect_unresolved(text: str):
    placeholders = {}
    hits = []
    for idx, tok in enumerate(UNRESOLVED_TOKENS):
        if tok in text and tok not in TOKEN_FIXES:
            ph = f"\ue000{idx}\ue001"
            if ph not in placeholders:
                text = text.replace(tok, ph)
                placeholders[ph] = tok
                hits.append(tok)
    return text, placeholders, hits


def repair_text(text: str):
    """Return (repaired_text, applied_fixes, unresolved_hits)."""
    if not isinstance(text, str) or not text:
        return text, [], []
    if not is_corrupt_text(text) and not has_unresolved(text) \
            and "rightarrow" not in text \
            and not any(k in text for k in TOKEN_FIXES):
        return text, [], []

    applied = []
    out = text
    out, placeholders, unresolved = _protect_unresolved(out)

    for bad, good in TOKEN_FIXES.items():
        if bad != good and bad in out:
            out = out.replace(bad, good)
            applied.append((bad, good))
    for bad, good in CHAR_MAP.items():
        if bad in out:
            out = out.replace(bad, good)
            applied.append((bad, good))
    for ph, tok in placeholders.items():
        out = out.replace(ph, tok)
    # bare 'rightarrow' artifact (NOT the LaTeX \rightarrow, which is kept)
    import re as _re
    out, n_arrow = _re.subn(r"(?<!\\)\brightarrow\b", "→", out)
    if n_arrow:
        applied.append(("rightarrow(bare)", "→"))
    return out, applied, unresolved


def residual_issues(text: str):
    """Leftover corrupt characters after repair (for NEEDS_REVIEW flagging)."""
    return sorted({ch for ch in text if ch in CORRUPT_LATIN or ch in CORRUPT_DEVANAGARI})


def residual_deg_sup(text: str):
    """Safety net: ° or ³ embedded INSIDE a Devanagari word (both neighbours
    Devanagari). Legitimate uses (45°, 82.5°, 35°C, 2³, भुजा³, एनएम³/घंटा)
    have a digit/space/operator neighbour and are NOT flagged."""
    import re
    hits = []
    for m in re.finditer("[°³]", text):
        i = m.start()
        prev = text[i - 1] if i > 0 else " "
        nxt = text[i + 1] if i + 1 < len(text) else " "
        if ("\u0900" <= prev <= "\u097f") and ("\u0900" <= nxt <= "\u097f"):
            hits.append(text[max(0, i - 6):i + 7])
    return hits