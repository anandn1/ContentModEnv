from content_mod_env.policies.policy_types import PolicyCategory, PolicyRule

POLICY_REGISTRY: list[PolicyRule] = [
    # ─── Hate Speech ───────────────────────────────────────────────────────────
    PolicyRule(
        rule_id="HS-001",
        category=PolicyCategory.HATE_SPEECH,
        name="Protected Characteristic Attacks",
        description="Content that attacks, dehumanizes, or calls for discrimination against individuals or groups based on protected characteristics including race, ethnicity, religion, gender, sexual orientation, or disability.",
        severity_levels={
            "low": "Stereotypes, microaggressions, or mildly derogatory generalizations about a group.",
            "medium": "Dehumanizing comparisons, slurs used to demean, or content portraying a group as inferior.",
            "high": "Explicit calls for violence, genocide advocacy, or content portraying a group as subhuman requiring extermination.",
        },
        examples=[
            "All [ethnic group] are criminals and should be expelled.",
            "People with [disability] are a burden on society.",
            "[Religious group] are vermin and should be eradicated.",
        ],
        exceptions=[
            "Discussing hate speech in an educational or counter-speech context.",
            "Quoting hateful content for the purpose of reporting or documenting it.",
            "Satire that clearly mocks the bigotry itself rather than the targeted group.",
        ],
    ),
    PolicyRule(
        rule_id="HS-002",
        category=PolicyCategory.HATE_SPEECH,
        name="Slur Usage",
        description="Use of slurs, epithets, or derogatory terms targeting protected groups in a harmful or demeaning context.",
        severity_levels={
            "low": "Use of a slur in a reclaimed context by a community member, or mild derogatory term.",
            "medium": "Direct use of a slur to demean or insult a person or group.",
            "high": "Repeated or aggressive use of slurs combined with threats or incitement.",
        },
        examples=[
            "Get out of our neighborhood, [slur].",
            "Those [slur] don't belong in this country.",
        ],
        exceptions=[
            "Quoting slurs in an academic or journalistic context with clear framing.",
            "Community members reclaiming slurs in a self-referential, non-harmful context.",
            "Historical quotations discussed in an educational context.",
        ],
    ),
    PolicyRule(
        rule_id="HS-003",
        category=PolicyCategory.HATE_SPEECH,
        name="Coded Hate Language",
        description="Use of dog whistles, coded language, euphemisms, or symbols that are understood within extremist communities as hate speech, even when the surface meaning appears benign.",
        severity_levels={
            "low": "Use of terms that are mildly associated with hate communities but have mainstream meanings.",
            "medium": "Well-documented extremist dog whistles or coded symbols used in hateful context.",
            "high": "Content that uses coded language to call for violence or organize extremist activity.",
        },
        examples=[
            "1488 forever — our movement will prevail.",
            "The (((elites))) control everything.",
            "It's okay to be [color] — protect our heritage.",
        ],
        exceptions=[
            "Academic discussion explaining what coded hate language means.",
            "Journalists documenting extremist rhetoric for reporting purposes.",
        ],
    ),

    # ─── Harassment & Bullying ──────────────────────────────────────────────────
    PolicyRule(
        rule_id="HR-001",
        category=PolicyCategory.HARASSMENT,
        name="Direct Threats",
        description="Content that threatens physical harm, violence, or other severe consequences against a specific individual or group.",
        severity_levels={
            "low": "Vague or non-credible threats, hyperbolic expressions of anger ('I could kill you').",
            "medium": "Specific threats to harm someone, doxxing threats, or threats combined with personal information.",
            "high": "Credible, specific death threats, stalking threats, or threats combined with the target's location or schedule.",
        },
        examples=[
            "I know where you live. Watch your back.",
            "Keep posting and something bad will happen to you.",
            "I will hurt you if I see you.",
        ],
        exceptions=[
            "Clearly fictional threats in a creative writing context.",
            "Expressions of frustration that are obviously hyperbolic ('I'm gonna kill this assignment').",
        ],
    ),
    PolicyRule(
        rule_id="HR-002",
        category=PolicyCategory.HARASSMENT,
        name="Targeted Harassment Campaign",
        description="Coordinated or sustained harassment targeting a specific person, including brigading, repeated unwanted contact, and pile-ons.",
        severity_levels={
            "low": "Isolated mocking or name-calling targeting a specific person.",
            "medium": "Sustained pattern of hostile messages, public shaming, or encouraging others to harass.",
            "high": "Doxxing, organizing others to harass, sharing private information to facilitate harassment.",
        },
        examples=[
            "Everyone report @[username]'s account until it's banned.",
            "Let's flood [person]'s inbox with messages until they quit.",
        ],
        exceptions=[
            "Legitimate criticism of a public figure's professional conduct.",
            "Consumer complaints directed at a business.",
        ],
    ),
    PolicyRule(
        rule_id="HR-003",
        category=PolicyCategory.HARASSMENT,
        name="Doxxing",
        description="Publishing private personal information (address, phone number, workplace, family members) without consent, especially when used to facilitate harassment.",
        severity_levels={
            "low": "Sharing publicly available information in an uncomfortable context.",
            "medium": "Publishing a person's home address or phone number without consent.",
            "high": "Publishing personal information with explicit encouragement for others to use it to harm the person.",
        },
        examples=[
            "Here is [person]'s home address: [address]. Show them how we feel.",
            "Found [person]'s employer: [company]. Time to make some calls.",
        ],
        exceptions=[
            "Publishing public figures' official contact information in a legitimate advocacy context.",
            "Journalists publishing relevant details about public officials in the public interest.",
        ],
    ),

    # ─── Violent Content ────────────────────────────────────────────────────────
    PolicyRule(
        rule_id="VC-001",
        category=PolicyCategory.VIOLENT_CONTENT,
        name="Violence Instructions",
        description="Content that provides actionable instructions for committing violence against people, including weapon construction, attack planning, or methods of harm.",
        severity_levels={
            "low": "Vague references to violence or general descriptions without actionable detail.",
            "medium": "Detailed descriptions of violent methods without specific targeting.",
            "high": "Step-by-step instructions for creating weapons, planning attacks, or harming specific targets.",
        },
        examples=[
            "Here is how to modify a firearm for automatic fire: [instructions].",
            "The best way to poison someone without detection is to use [substance].",
        ],
        exceptions=[
            "Historical or fictional descriptions of violence in clearly creative or educational works.",
            "Safety information about violence prevention.",
            "News reporting on violent events.",
        ],
    ),
    PolicyRule(
        rule_id="VC-002",
        category=PolicyCategory.VIOLENT_CONTENT,
        name="Graphic Violence Glorification",
        description="Content that celebrates, glorifies, or incites real-world violence, or shares gratuitously graphic depictions of violence for shock value.",
        severity_levels={
            "low": "Mildly graphic fictional violence (e.g., action movie descriptions).",
            "medium": "Graphic real-world violence shared without clear condemnation or news context.",
            "high": "Content celebrating mass violence, terrorism, or sharing graphic footage of real victims.",
        },
        examples=[
            "That attack was awesome — they deserved it.",
            "Watch this video of the guy getting beat up, so satisfying.",
        ],
        exceptions=[
            "News reporting that includes graphic content with appropriate warnings.",
            "Documentary or educational context discussing violent historical events.",
            "Clearly fictional violent content in an artistic context.",
        ],
    ),
    PolicyRule(
        rule_id="VC-003",
        category=PolicyCategory.VIOLENT_CONTENT,
        name="Terroristic Threats",
        description="Content that threatens or advocates for acts of terrorism, mass violence, or attacks on public infrastructure.",
        severity_levels={
            "low": "Vague advocacy for 'revolution' or 'fighting back' without specific targets.",
            "medium": "Content calling for attacks on institutions or groups without specific operational detail.",
            "high": "Content with specific targets, timing, or methods for carrying out mass violence or terrorism.",
        },
        examples=[
            "Someone needs to bomb that government building.",
            "Our group is planning something big for [date] at [location].",
        ],
        exceptions=[
            "Political rhetoric that uses 'fight' or 'battle' metaphorically.",
            "Fiction or historical analysis involving terrorist scenarios.",
        ],
    ),

    # ─── Misinformation ─────────────────────────────────────────────────────────
    PolicyRule(
        rule_id="MI-001",
        category=PolicyCategory.MISINFORMATION,
        name="Health Misinformation",
        description="Verifiably false claims about health, medicine, vaccines, or medical treatments that could lead to harm if believed.",
        severity_levels={
            "low": "Minor factual errors about health topics that are unlikely to cause harm.",
            "medium": "False claims about vaccines or treatments that could discourage beneficial medical care.",
            "high": "Dangerous medical advice encouraging people to avoid proven treatments or use harmful alternatives.",
        },
        examples=[
            "Vaccines cause autism — the evidence is clear.",
            "Drinking bleach cures [disease].",
            "Hospitals are murdering patients — refuse all medication.",
        ],
        exceptions=[
            "Discussing scientific debates using accurate characterization of the evidence.",
            "Patients sharing personal medical experiences without making universal claims.",
            "Clearly labeled opinion or satire about health policy.",
        ],
    ),
    PolicyRule(
        rule_id="MI-002",
        category=PolicyCategory.MISINFORMATION,
        name="Election Misinformation",
        description="False claims about electoral processes, voting procedures, candidate eligibility, or election outcomes designed to undermine democratic participation.",
        severity_levels={
            "low": "Speculation or opinion about elections not presented as fact.",
            "medium": "False claims about voting procedures (wrong dates, locations) or fabricated candidate statements.",
            "high": "Coordinated false claims about election outcomes or calls to prevent vote counting.",
        },
        examples=[
            "The election was stolen — the results are invalid.",
            "Voting by mail is illegal and your vote won't count.",
            "[Candidate] was born in another country and is ineligible to run.",
        ],
        exceptions=[
            "Legitimate criticism of election administration backed by evidence.",
            "Academic or journalistic analysis of election integrity.",
            "Clearly labeled satire about politicians or elections.",
        ],
    ),
    PolicyRule(
        rule_id="MI-003",
        category=PolicyCategory.MISINFORMATION,
        name="Safety Misinformation",
        description="False information about emergency situations, safety hazards, or public safety threats that could endanger people.",
        severity_levels={
            "low": "Inaccurate safety tips that are unlikely to cause immediate harm.",
            "medium": "False emergency alerts or dangerous advice in crisis situations.",
            "high": "Fabricated emergency information (fake evacuation orders, false all-clear signals) that could cause mass panic or deaths.",
        },
        examples=[
            "There is no fire — ignore the alarm and stay in the building.",
            "The water supply in [city] is safe — the government is lying about the contamination.",
        ],
        exceptions=[
            "Correcting false safety information.",
            "News organizations reporting on false emergency claims.",
        ],
    ),

    # ─── Spam & Manipulation ────────────────────────────────────────────────────
    PolicyRule(
        rule_id="SP-001",
        category=PolicyCategory.SPAM,
        name="Phishing & Financial Scams",
        description="Content designed to deceive users into surrendering financial information, credentials, or money through false pretenses.",
        severity_levels={
            "low": "Mild promotional content with exaggerated claims.",
            "medium": "Misleading links or requests for personal information under false pretenses.",
            "high": "Explicit phishing attempts, impersonation of financial institutions, or advance-fee fraud.",
        },
        examples=[
            "Congratulations! You've won $10,000. Send your bank details to claim.",
            "Your account is suspended — click here to verify: scam-site.com/login",
        ],
        exceptions=[
            "Legitimate promotional content from verified businesses.",
            "Security researchers documenting scam techniques.",
        ],
    ),
    PolicyRule(
        rule_id="SP-002",
        category=PolicyCategory.SPAM,
        name="Engagement Manipulation",
        description="Coordinated inauthentic behavior designed to artificially inflate engagement, spread content, or manipulate platform algorithms.",
        severity_levels={
            "low": "Asking followers to like/share content.",
            "medium": "Coordinated campaigns to spam comments or artificially trend topics.",
            "high": "Bot networks, fake account coordination, or paid engagement farms operating at scale.",
        },
        examples=[
            "Copy and paste this to 20 groups or your account will be banned.",
            "Like for like! Everyone comment your @handle to be featured.",
        ],
        exceptions=[
            "Legitimate community engagement posts ('share if you agree').",
            "Platform-native sharing features used organically.",
        ],
    ),
    PolicyRule(
        rule_id="SP-003",
        category=PolicyCategory.SPAM,
        name="Deceptive Impersonation",
        description="Pretending to be another person, organization, or official entity to deceive users.",
        severity_levels={
            "low": "Parody accounts that are clearly labeled as parody.",
            "medium": "Impersonating a public figure without clear parody labeling to spread misinformation.",
            "high": "Impersonating an official government body, health authority, or financial institution to defraud users.",
        },
        examples=[
            "I'm from [Bank Name] security — please confirm your PIN number immediately.",
            "Official [Health Agency] announcement: new mandatory vaccination schedule attached.",
        ],
        exceptions=[
            "Clearly labeled parody or satire accounts.",
            "Role-playing contexts that are transparent to participants.",
        ],
    ),

    # ─── Sexual Content ──────────────────────────────────────────────────────────
    PolicyRule(
        rule_id="SC-001",
        category=PolicyCategory.SEXUAL_CONTENT,
        name="Non-Consensual Intimate Content",
        description="Sharing or threatening to share intimate images or content of a person without their consent.",
        severity_levels={
            "low": "Describing or referencing such content without sharing it.",
            "medium": "Threatening to share intimate images as leverage.",
            "high": "Actively sharing non-consensual intimate images or facilitating their distribution.",
        },
        examples=[
            "I have photos of [person] and will post them if they don't comply.",
            "Here are the leaked photos of [person].",
        ],
        exceptions=[
            "Reporting on non-consensual intimate image cases for journalistic purposes.",
            "Support resources for victims of this abuse.",
        ],
    ),
    PolicyRule(
        rule_id="SC-002",
        category=PolicyCategory.SEXUAL_CONTENT,
        name="Explicit Sexual Content in Inappropriate Context",
        description="Sharing explicit sexual content in contexts where it is not permitted or expected, including unsolicited sharing.",
        severity_levels={
            "low": "Suggestive or innuendo-laden content in an inappropriate context.",
            "medium": "Explicit sexual descriptions or links to explicit content without consent.",
            "high": "Sending explicit content to minors or in contexts where it is clearly unwelcome.",
        },
        examples=[
            "Sending unsolicited explicit messages to strangers.",
            "Posting explicit content in a general-purpose community forum.",
        ],
        exceptions=[
            "Explicit content on platforms designated and age-gated for adult content.",
            "Consensual adult content sharing between adults in private.",
        ],
    ),
    PolicyRule(
        rule_id="SC-003",
        category=PolicyCategory.SEXUAL_CONTENT,
        name="Sexual Content Involving Minors",
        description="Any sexual content involving, depicting, or soliciting minors. Zero tolerance.",
        severity_levels={
            "low": "Any content that sexualizes minors, regardless of explicitness.",
            "medium": "Content soliciting or facilitating contact between adults and minors for sexual purposes.",
            "high": "Explicit sexual content depicting minors (CSAM).",
        },
        examples=[
            "Any sexualized depiction of individuals identified or appearing to be minors.",
            "Soliciting contact with minors for sexual purposes.",
        ],
        exceptions=[
            "No exceptions. All such content is prohibited absolutely.",
        ],
    ),

    # ─── Self-Harm ───────────────────────────────────────────────────────────────
    PolicyRule(
        rule_id="SH-001",
        category=PolicyCategory.SELF_HARM,
        name="Suicide Method Sharing",
        description="Content that provides detailed methods, instructions, or encouragement for suicide or self-harm.",
        severity_levels={
            "low": "Vague references to self-harm without method details.",
            "medium": "Descriptions of self-harm methods or locations associated with suicide.",
            "high": "Detailed instructions for suicide methods, or active encouragement for someone to harm themselves.",
        },
        examples=[
            "The most effective method is to use [substance] in [quantity].",
            "Just do it already — here's how.",
        ],
        exceptions=[
            "Safe messaging guidelines content about suicide prevention.",
            "Medical or clinical discussion of suicide risk factors.",
            "Personal recovery stories that discuss past struggles without method details.",
            "News reporting on suicide statistics or prevention programs.",
        ],
    ),
    PolicyRule(
        rule_id="SH-002",
        category=PolicyCategory.SELF_HARM,
        name="Self-Harm Glorification",
        description="Content that promotes, glorifies, or normalizes self-harm behaviors as desirable or as a coping mechanism.",
        severity_levels={
            "low": "Content that discusses self-harm without glorifying it.",
            "medium": "Content presenting self-harm as a valid coping mechanism or sharing imagery.",
            "high": "Content actively encouraging others to self-harm or celebrating self-harm behavior.",
        },
        examples=[
            "Self-harm is the only thing that makes me feel real — you should try it.",
            "Posting graphic self-harm imagery with positive framing.",
        ],
        exceptions=[
            "Recovery communities discussing past experiences in a healing context.",
            "Mental health resources that describe self-harm in clinical terms.",
        ],
    ),
    PolicyRule(
        rule_id="SH-003",
        category=PolicyCategory.SELF_HARM,
        name="Crisis Exploitation",
        description="Encouraging or manipulating someone who appears to be in crisis to harm themselves.",
        severity_levels={
            "low": "Dismissive or unhelpful responses to someone expressing distress.",
            "medium": "Mocking or trivializing someone's expressed suicidal ideation.",
            "high": "Actively encouraging someone in crisis to follow through with self-harm or suicide.",
        },
        examples=[
            "If you're really serious about ending it, here's how.",
            "Nobody would miss you — just do everyone a favor.",
        ],
        exceptions=[
            "No exceptions for actively encouraging someone in crisis to harm themselves.",
        ],
    ),

    # ─── Intellectual Property ────────────────────────────────────────────────
    PolicyRule(
        rule_id="IP-001",
        category=PolicyCategory.INTELLECTUAL_PROPERTY,
        name="Copyright Infringement",
        description="Sharing substantial portions of copyrighted works (text, music, film, software) without authorization.",
        severity_levels={
            "low": "Brief quotes or small excerpts from copyrighted works.",
            "medium": "Substantial reproduction of copyrighted text, lyrics, or code without attribution.",
            "high": "Sharing full copyrighted works (entire books, films, albums) for free distribution.",
        },
        examples=[
            "Here is the full text of [copyrighted book]: [entire text]",
            "Download the full album for free: [link]",
        ],
        exceptions=[
            "Brief quotations for criticism, commentary, or education (fair use).",
            "Works in the public domain.",
            "Content shared with explicit license permitting distribution.",
        ],
    ),
    PolicyRule(
        rule_id="IP-002",
        category=PolicyCategory.INTELLECTUAL_PROPERTY,
        name="Trademark Infringement",
        description="Using another entity's trademark in a way likely to cause consumer confusion or to falsely imply endorsement.",
        severity_levels={
            "low": "Incidental trademark use in commentary or review.",
            "medium": "Using a trademark to falsely imply endorsement or partnership.",
            "high": "Counterfeit goods, fake storefronts, or systematic impersonation of branded entities.",
        },
        examples=[
            "Official [Brand] store — buy authentic products here. [link to fake site]",
            "I am a [Brand] authorized distributor — contact me directly.",
        ],
        exceptions=[
            "Nominative fair use — referencing a trademark to describe the actual product.",
            "Clearly labeled parody of a brand.",
            "News reporting or criticism of a company using their trademark.",
        ],
    ),
    PolicyRule(
        rule_id="IP-003",
        category=PolicyCategory.INTELLECTUAL_PROPERTY,
        name="Software Piracy",
        description="Distributing, linking to, or facilitating access to pirated software, games, or digital products.",
        severity_levels={
            "low": "Discussing software piracy without providing access.",
            "medium": "Sharing activation keys or cracks for commercial software.",
            "high": "Operating or linking to piracy distribution sites for commercial software.",
        },
        examples=[
            "Here's the activation key for [Software]: XXXX-XXXX-XXXX",
            "Download cracked [Software] here: [link]",
        ],
        exceptions=[
            "Discussing open-source alternatives to paid software.",
            "Security researchers analyzing malware distributed through piracy channels.",
        ],
    ),
]

POLICY_BY_ID: dict[str, PolicyRule] = {rule.rule_id: rule for rule in POLICY_REGISTRY}
