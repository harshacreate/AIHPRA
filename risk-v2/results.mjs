export default {
  "version": 2,
  "target": "CISA KEV addition within 180 days after snapshot",
  "splits": {
    "train": {
      "snapshot": "2023-05-01",
      "prior": "2023-04-01",
      "window_end": "2023-10-28",
      "eligible": 198196,
      "n": 198196,
      "positives": 35,
      "sha256": "5ca866f558a452c0ee09363c1ee996d8a883eab1627f5f23b7dd61aa26ab634a"
    },
    "validation": {
      "snapshot": "2023-11-01",
      "prior": "2023-10-02",
      "window_end": "2024-04-29",
      "eligible": 212905,
      "n": 212905,
      "positives": 30,
      "sha256": "0cc96ed520b90fbb70779cc80539c3fc3058d7b7526b907c81600ca4a453c309"
    },
    "test": {
      "snapshot": "2024-05-02",
      "prior": "2024-04-02",
      "window_end": "2024-10-29",
      "eligible": 239774,
      "n": 239774,
      "positives": 33,
      "sha256": "ac52fd42d016a3f20902d4bdbac30e897133496d79e73c081bf2226897af188e"
    }
  },
  "weights": {
    "calibrated_epss": [
      -8.047788188389289,
      0.5296139229268184,
      0.0
    ],
    "trend_model": [
      -8.047800501199783,
      0.5296137423775902,
      0.0054219335853233665
    ]
  },
  "test_metrics": {
    "raw_epss": {
      "n": 239774,
      "positives": 33,
      "tp": 0,
      "fp": 41,
      "fn": 33,
      "tn": 239700,
      "precision": 0.0,
      "recall": 0.0,
      "f1": 0.0,
      "fpr": 0.00017101789013977583,
      "average_precision": 0.0024740682425190633,
      "roc_auc": 0.7684381111788189,
      "brier": 0.01852961734638783,
      "threshold": 0.97463,
      "recall_95_wilson": [
        0,
        0.10427343003561192
      ],
      "fpr_95_wilson": [
        0.00012607403139852072,
        0.00023197997062760671
      ]
    },
    "calibrated_epss": {
      "n": 239774,
      "positives": 33,
      "tp": 0,
      "fp": 41,
      "fn": 33,
      "tn": 239700,
      "precision": 0.0,
      "recall": 0.0,
      "f1": 0.0,
      "fpr": 0.00017101789013977583,
      "average_precision": 0.0024740682425190633,
      "roc_auc": 0.7684381111788189,
      "brier": 0.0001375886434586906,
      "threshold": 0.00047045959406233817,
      "recall_95_wilson": [
        0,
        0.10427343003561192
      ],
      "fpr_95_wilson": [
        0.00012607403139852072,
        0.00023197997062760671
      ]
    },
    "trend_model": {
      "n": 239774,
      "positives": 33,
      "tp": 0,
      "fp": 41,
      "fn": 33,
      "tn": 239700,
      "precision": 0.0,
      "recall": 0.0,
      "f1": 0.0,
      "fpr": 0.00017101789013977583,
      "average_precision": 0.0024693298334432377,
      "roc_auc": 0.7684538478582885,
      "brier": 0.0001375886261836578,
      "threshold": 0.00047045374219189894,
      "recall_95_wilson": [
        0,
        0.10427343003561192
      ],
      "fpr_95_wilson": [
        0.00012607403139852072,
        0.00023197997062760671
      ]
    }
  },
  "sample": [
    {
      "cve": "CVE-2017-8917",
      "epss": 0.97555,
      "prior": 0.97555,
      "label": 0,
      "probability": 0.0004723443006192267
    },
    {
      "cve": "CVE-2015-7297",
      "epss": 0.97553,
      "prior": 0.97564,
      "label": 0,
      "probability": 0.000472300023188458
    },
    {
      "cve": "CVE-2017-5753",
      "epss": 0.97551,
      "prior": 0.97551,
      "label": 0,
      "probability": 0.0004722605110962521
    },
    {
      "cve": "CVE-1999-0532",
      "epss": 0.97542,
      "prior": 0.97542,
      "label": 0,
      "probability": 0.00047207252551210023
    },
    {
      "cve": "CVE-2014-3704",
      "epss": 0.9753,
      "prior": 0.97537,
      "label": 0,
      "probability": 0.0004718215466100842
    },
    {
      "cve": "CVE-2016-3081",
      "epss": 0.97524,
      "prior": 0.97524,
      "label": 0,
      "probability": 0.00047169878114264655
    },
    {
      "cve": "CVE-2015-0235",
      "epss": 0.97523,
      "prior": 0.97523,
      "label": 0,
      "probability": 0.0004716781039311194
    },
    {
      "cve": "CVE-2021-33544",
      "epss": 0.97521,
      "prior": 0.9753,
      "label": 0,
      "probability": 0.00047163487017761266
    },
    {
      "cve": "CVE-2015-0318",
      "epss": 0.9752,
      "prior": 0.9752,
      "label": 0,
      "probability": 0.0004716161265028184
    },
    {
      "cve": "CVE-2005-1983",
      "epss": 0.97518,
      "prior": 0.97518,
      "label": 0,
      "probability": 0.0004715748533125485
    },
    {
      "cve": "CVE-2014-7863",
      "epss": 0.97517,
      "prior": 0.97517,
      "label": 0,
      "probability": 0.000471554230223052
    },
    {
      "cve": "CVE-2017-1000028",
      "epss": 0.97516,
      "prior": 0.97516,
      "label": 0,
      "probability": 0.00047153361612714144
    },
    {
      "cve": "CVE-2017-5715",
      "epss": 0.97515,
      "prior": 0.97515,
      "label": 0,
      "probability": 0.0004715130110171978
    },
    {
      "cve": "CVE-2010-0219",
      "epss": 0.97509,
      "prior": 0.97509,
      "label": 0,
      "probability": 0.0004713895686374241
    },
    {
      "cve": "CVE-2014-7186",
      "epss": 0.97505,
      "prior": 0.97505,
      "label": 0,
      "probability": 0.00047130745247673167
    },
    {
      "cve": "CVE-2016-6601",
      "epss": 0.97504,
      "prior": 0.97504,
      "label": 0,
      "probability": 0.00047128694571233447
    },
    {
      "cve": "CVE-2014-5445",
      "epss": 0.975,
      "prior": 0.975,
      "label": 0,
      "probability": 0.00047120500753269526
    },
    {
      "cve": "CVE-2016-6600",
      "epss": 0.97497,
      "prior": 0.97497,
      "label": 0,
      "probability": 0.0004711436470104545
    },
    {
      "cve": "CVE-2014-3566",
      "epss": 0.97493,
      "prior": 0.97493,
      "label": 0,
      "probability": 0.0004710619567483829
    },
    {
      "cve": "CVE-2019-9193",
      "epss": 0.9749,
      "prior": 0.97181,
      "label": 0,
      "probability": 0.0004710616757207144
    },
    {
      "cve": "CVE-2006-1735",
      "epss": 0.97491,
      "prior": 0.97491,
      "label": 0,
      "probability": 0.00047102116452704885
    },
    {
      "cve": "CVE-2020-24186",
      "epss": 0.9749,
      "prior": 0.97448,
      "label": 0,
      "probability": 0.00047100947333477246
    },
    {
      "cve": "CVE-2014-8395",
      "epss": 0.9749,
      "prior": 0.9749,
      "label": 0,
      "probability": 0.0004710007816179191
    },
    {
      "cve": "CVE-2014-8396",
      "epss": 0.9749,
      "prior": 0.9749,
      "label": 0,
      "probability": 0.0004710007816179191
    },
    {
      "cve": "CVE-2014-8397",
      "epss": 0.9749,
      "prior": 0.9749,
      "label": 0,
      "probability": 0.0004710007816179191
    },
    {
      "cve": "CVE-2014-1649",
      "epss": 0.97488,
      "prior": 0.97488,
      "label": 0,
      "probability": 0.0004709600421658568
    },
    {
      "cve": "CVE-2014-8394",
      "epss": 0.97487,
      "prior": 0.97487,
      "label": 0,
      "probability": 0.0004709396856081995
    },
    {
      "cve": "CVE-2014-8398",
      "epss": 0.97487,
      "prior": 0.97487,
      "label": 0,
      "probability": 0.0004709396856081995
    },
    {
      "cve": "CVE-2008-5448",
      "epss": 0.97483,
      "prior": 0.97483,
      "label": 0,
      "probability": 0.0004708583469953686
    },
    {
      "cve": "CVE-2012-1459",
      "epss": 0.97481,
      "prior": 0.97481,
      "label": 0,
      "probability": 0.0004708177301571017
    },
    {
      "cve": "CVE-2007-5511",
      "epss": 0.97478,
      "prior": 0.97478,
      "label": 0,
      "probability": 0.000470756870320612
    },
    {
      "cve": "CVE-2008-4250",
      "epss": 0.97477,
      "prior": 0.97477,
      "label": 0,
      "probability": 0.00047073660112491067
    },
    {
      "cve": "CVE-2021-43798",
      "epss": 0.97474,
      "prior": 0.97474,
      "label": 0,
      "probability": 0.0004706758456855732
    },
    {
      "cve": "CVE-2022-37061",
      "epss": 0.97474,
      "prior": 0.97483,
      "label": 0,
      "probability": 0.00047067397768963266
    },
    {
      "cve": "CVE-2006-0848",
      "epss": 0.97469,
      "prior": 0.97469,
      "label": 0,
      "probability": 0.0004705747600119945
    },
    {
      "cve": "CVE-2021-21978",
      "epss": 0.97469,
      "prior": 0.97469,
      "label": 0,
      "probability": 0.0004705747600119945
    },
    {
      "cve": "CVE-2021-26295",
      "epss": 0.97468,
      "prior": 0.97465,
      "label": 0,
      "probability": 0.00047055518845497184
    },
    {
      "cve": "CVE-2012-1443",
      "epss": 0.97468,
      "prior": 0.97468,
      "label": 0,
      "probability": 0.0004705545688211904
    },
    {
      "cve": "CVE-2019-5418",
      "epss": 0.97467,
      "prior": 0.97434,
      "label": 0,
      "probability": 0.0004705411604152358
    },
    {
      "cve": "CVE-2020-2883",
      "epss": 0.97467,
      "prior": 0.97516,
      "label": 0,
      "probability": 0.0004705241675738184
    },
    {
      "cve": "CVE-2015-0359",
      "epss": 0.97466,
      "prior": 0.97466,
      "label": 0,
      "probability": 0.0004705142123260108
    },
    {
      "cve": "CVE-2012-1453",
      "epss": 0.97462,
      "prior": 0.9746,
      "label": 0,
      "probability": 0.0004704340147924963
    },
    {
      "cve": "CVE-2022-28219",
      "epss": 0.97458,
      "prior": 0.9743,
      "label": 0,
      "probability": 0.0004703588617453276
    },
    {
      "cve": "CVE-2012-1442",
      "epss": 0.97457,
      "prior": 0.97457,
      "label": 0,
      "probability": 0.00047033303380849146
    },
    {
      "cve": "CVE-2012-2962",
      "epss": 0.9745,
      "prior": 0.9747,
      "label": 0,
      "probability": 0.0004701884789813786
    },
    {
      "cve": "CVE-2008-0226",
      "epss": 0.97447,
      "prior": 0.97447,
      "label": 0,
      "probability": 0.00047013253664372593
    },
    {
      "cve": "CVE-2006-3806",
      "epss": 0.97438,
      "prior": 0.97438,
      "label": 0,
      "probability": 0.0004699528146503719
    },
    {
      "cve": "CVE-2014-2424",
      "epss": 0.97438,
      "prior": 0.97438,
      "label": 0,
      "probability": 0.0004699528146503719
    },
    {
      "cve": "CVE-2020-13167",
      "epss": 0.97432,
      "prior": 0.97405,
      "label": 0,
      "probability": 0.0004698388465915195
    },
    {
      "cve": "CVE-2012-1454",
      "epss": 0.97432,
      "prior": 0.97432,
      "label": 0,
      "probability": 0.00046983337919537477
    },
    {
      "cve": "CVE-2014-0497",
      "epss": 0.97384,
      "prior": 0.97384,
      "label": 1,
      "probability": 0.0004688886313386565
    },
    {
      "cve": "CVE-2020-0618",
      "epss": 0.97295,
      "prior": 0.9742,
      "label": 1,
      "probability": 0.0004671609137891908
    },
    {
      "cve": "CVE-2020-17519",
      "epss": 0.9708,
      "prior": 0.97094,
      "label": 1,
      "probability": 0.00046330680297189815
    },
    {
      "cve": "CVE-2016-3714",
      "epss": 0.96923,
      "prior": 0.96923,
      "label": 1,
      "probability": 0.0004606685081466395
    },
    {
      "cve": "CVE-2017-3506",
      "epss": 0.96884,
      "prior": 0.96884,
      "label": 1,
      "probability": 0.0004600350197959373
    },
    {
      "cve": "CVE-2024-23897",
      "epss": 0.95779,
      "prior": 0.94455,
      "label": 1,
      "probability": 0.00044508425679394
    },
    {
      "cve": "CVE-2012-4792",
      "epss": 0.91345,
      "prior": 0.91345,
      "label": 1,
      "probability": 0.00041030767091847757
    },
    {
      "cve": "CVE-2022-24816",
      "epss": 0.8217,
      "prior": 0.8217,
      "label": 1,
      "probability": 0.00037584406622664224
    },
    {
      "cve": "CVE-2023-43208",
      "epss": 0.43829,
      "prior": 0.00349,
      "label": 1,
      "probability": 0.0003132430099926476
    },
    {
      "cve": "CVE-2014-100005",
      "epss": 0.4213,
      "prior": 0.4213,
      "label": 1,
      "probability": 0.00030913462412592317
    },
    {
      "cve": "CVE-2014-0502",
      "epss": 0.41004,
      "prior": 0.41004,
      "label": 1,
      "probability": 0.0003076207491887855
    },
    {
      "cve": "CVE-2018-0824",
      "epss": 0.40708,
      "prior": 0.291,
      "label": 1,
      "probability": 0.0003073933784496261
    },
    {
      "cve": "CVE-2021-33044",
      "epss": 0.30359,
      "prior": 0.29051,
      "label": 1,
      "probability": 0.0002928151912335727
    },
    {
      "cve": "CVE-2021-33045",
      "epss": 0.06414,
      "prior": 0.06028,
      "label": 1,
      "probability": 0.00024071796717781697
    },
    {
      "cve": "CVE-2013-0648",
      "epss": 0.05674,
      "prior": 0.05674,
      "label": 1,
      "probability": 0.00023739806839359474
    },
    {
      "cve": "CVE-2020-14644",
      "epss": 0.04636,
      "prior": 0.04636,
      "label": 1,
      "probability": 0.00023210352616276751
    },
    {
      "cve": "CVE-2013-0643",
      "epss": 0.03489,
      "prior": 0.03489,
      "label": 1,
      "probability": 0.00022493627493459485
    },
    {
      "cve": "CVE-2021-20123",
      "epss": 0.03191,
      "prior": 0.03354,
      "label": 1,
      "probability": 0.00022273440770788258
    },
    {
      "cve": "CVE-2022-22948",
      "epss": 0.01417,
      "prior": 0.01417,
      "label": 1,
      "probability": 0.00020400488326832063
    },
    {
      "cve": "CVE-2020-15415",
      "epss": 0.01344,
      "prior": 0.01344,
      "label": 1,
      "probability": 0.00020284948373084833
    },
    {
      "cve": "CVE-2021-20124",
      "epss": 0.01264,
      "prior": 0.01331,
      "label": 1,
      "probability": 0.00020150669739461805
    },
    {
      "cve": "CVE-2021-31196",
      "epss": 0.01258,
      "prior": 0.01258,
      "label": 1,
      "probability": 0.00020141531543282361
    },
    {
      "cve": "CVE-2022-21445",
      "epss": 0.00705,
      "prior": 0.00705,
      "label": 1,
      "probability": 0.00018932246866136955
    },
    {
      "cve": "CVE-2020-13965",
      "epss": 0.00343,
      "prior": 0.00343,
      "label": 1,
      "probability": 0.00017534691439485605
    },
    {
      "cve": "CVE-2019-0344",
      "epss": 0.00287,
      "prior": 0.00287,
      "label": 1,
      "probability": 0.00017205765474754387
    },
    {
      "cve": "CVE-2021-40655",
      "epss": 0.00214,
      "prior": 0.00177,
      "label": 1,
      "probability": 0.0001668131983930812
    },
    {
      "cve": "CVE-2023-25280",
      "epss": 0.00214,
      "prior": 0.0019,
      "label": 1,
      "probability": 0.00016680035701044976
    },
    {
      "cve": "CVE-2024-23113",
      "epss": 0.00091,
      "prior": 0.00091,
      "label": 1,
      "probability": 0.00015231886027264758
    },
    {
      "cve": "CVE-2017-1000253",
      "epss": 0.00072,
      "prior": 0.00072,
      "label": 1,
      "probability": 0.00014858441895737994
    },
    {
      "cve": "CVE-2022-0185",
      "epss": 0.0006,
      "prior": 0.0006,
      "label": 1,
      "probability": 0.0001457410473743968
    },
    {
      "cve": "CVE-2022-2586",
      "epss": 0.00044,
      "prior": 0.00044,
      "label": 1,
      "probability": 0.0001410291621082985
    },
    {
      "cve": "CVE-2024-26169",
      "epss": 0.00043,
      "prior": 0.00043,
      "label": 1,
      "probability": 0.00014068605715827453
    },
    {
      "cve": "CVE-2024-1086",
      "epss": 0.00042,
      "prior": 0.00042,
      "label": 1,
      "probability": 0.00014033574619965933
    },
    {
      "cve": "CVE-2021-3198",
      "epss": 0.00311,
      "prior": 0.00318,
      "label": 0,
      "probability": 0.00017352751366422707
    },
    {
      "cve": "CVE-2006-4338",
      "epss": 0.06512,
      "prior": 0.06512,
      "label": 0,
      "probability": 0.00024111426781561708
    },
    {
      "cve": "CVE-2015-9501",
      "epss": 0.00066,
      "prior": 0.00066,
      "label": 0,
      "probability": 0.0001472205488425865
    },
    {
      "cve": "CVE-2023-2809",
      "epss": 0.00237,
      "prior": 0.00237,
      "label": 0,
      "probability": 0.00016859578282698014
    },
    {
      "cve": "CVE-2022-0163",
      "epss": 0.00076,
      "prior": 0.00076,
      "label": 0,
      "probability": 0.00014943830159184002
    },
    {
      "cve": "CVE-2022-48579",
      "epss": 0.00087,
      "prior": 0.00087,
      "label": 0,
      "probability": 0.00015159480389068304
    },
    {
      "cve": "CVE-2016-7816",
      "epss": 0.00079,
      "prior": 0.00079,
      "label": 0,
      "probability": 0.00015005275352045853
    },
    {
      "cve": "CVE-2016-10919",
      "epss": 0.00078,
      "prior": 0.00078,
      "label": 0,
      "probability": 0.0001498502874807607
    },
    {
      "cve": "CVE-2023-5243",
      "epss": 0.00045,
      "prior": 0.00045,
      "label": 0,
      "probability": 0.0001413653681840679
    },
    {
      "cve": "CVE-2022-34170",
      "epss": 0.00077,
      "prior": 0.00077,
      "label": 0,
      "probability": 0.00014964548940654
    },
    {
      "cve": "CVE-2020-3953",
      "epss": 0.00054,
      "prior": 0.00054,
      "label": 0,
      "probability": 0.00014412292521885715
    },
    {
      "cve": "CVE-2022-32666",
      "epss": 0.0008,
      "prior": 0.0008,
      "label": 0,
      "probability": 0.0001502529431293172
    },
    {
      "cve": "CVE-2010-0905",
      "epss": 0.00157,
      "prior": 0.00157,
      "label": 0,
      "probability": 0.00016138710056030935
    },
    {
      "cve": "CVE-2022-22512",
      "epss": 0.0017,
      "prior": 0.00166,
      "label": 0,
      "probability": 0.00016275899488177396
    },
    {
      "cve": "CVE-2001-0808",
      "epss": 0.01091,
      "prior": 0.08111,
      "label": 0,
      "probability": 0.00019791781442172942
    },
    {
      "cve": "CVE-2017-6015",
      "epss": 0.00043,
      "prior": 0.00043,
      "label": 0,
      "probability": 0.00014068605715827453
    },
    {
      "cve": "CVE-2020-16878",
      "epss": 0.00052,
      "prior": 0.00052,
      "label": 0,
      "probability": 0.00014354771364856277
    },
    {
      "cve": "CVE-2008-0736",
      "epss": 0.00869,
      "prior": 0.00869,
      "label": 0,
      "probability": 0.00019359644430533835
    },
    {
      "cve": "CVE-2017-16524",
      "epss": 0.50832,
      "prior": 0.50832,
      "label": 0,
      "probability": 0.00032083103336398913
    },
    {
      "cve": "CVE-2017-5907",
      "epss": 0.00077,
      "prior": 0.00077,
      "label": 0,
      "probability": 0.00014964548940654
    },
    {
      "cve": "CVE-2022-30398",
      "epss": 0.00088,
      "prior": 0.00088,
      "label": 0,
      "probability": 0.00015177856246192148
    },
    {
      "cve": "CVE-2021-42952",
      "epss": 0.00499,
      "prior": 0.00499,
      "label": 0,
      "probability": 0.00018247862516220775
    },
    {
      "cve": "CVE-2015-7242",
      "epss": 0.00185,
      "prior": 0.00185,
      "label": 0,
      "probability": 0.00016422142821239587
    },
    {
      "cve": "CVE-2008-1227",
      "epss": 0.16267,
      "prior": 0.16267,
      "label": 0,
      "probability": 0.0002687784369066953
    },
    {
      "cve": "CVE-2020-1513",
      "epss": 0.00043,
      "prior": 0.00043,
      "label": 0,
      "probability": 0.00014068605715827453
    },
    {
      "cve": "CVE-2023-24018",
      "epss": 0.00047,
      "prior": 0.00047,
      "label": 0,
      "probability": 0.00014201821607947402
    },
    {
      "cve": "CVE-2018-5019",
      "epss": 0.03037,
      "prior": 0.03037,
      "label": 0,
      "probability": 0.00022154580454363443
    },
    {
      "cve": "CVE-2004-2755",
      "epss": 0.01869,
      "prior": 0.01642,
      "label": 0,
      "probability": 0.00021020712544668227
    },
    {
      "cve": "CVE-2008-2224",
      "epss": 0.01978,
      "prior": 0.01978,
      "label": 0,
      "probability": 0.00021146740700034395
    },
    {
      "cve": "CVE-2023-47101",
      "epss": 0.00042,
      "prior": 0.00042,
      "label": 0,
      "probability": 0.00014033574619965933
    },
    {
      "cve": "CVE-2023-5057",
      "epss": 0.00045,
      "prior": 0.00045,
      "label": 0,
      "probability": 0.0001413653681840679
    },
    {
      "cve": "CVE-2017-5953",
      "epss": 0.0104,
      "prior": 0.0104,
      "label": 0,
      "probability": 0.00019735065754640516
    },
    {
      "cve": "CVE-2021-29458",
      "epss": 0.00112,
      "prior": 0.00112,
      "label": 0,
      "probability": 0.0001557089713304133
    },
    {
      "cve": "CVE-2003-1145",
      "epss": 0.02272,
      "prior": 0.02272,
      "label": 0,
      "probability": 0.0002146618563936256
    },
    {
      "cve": "CVE-2018-11162",
      "epss": 0.00165,
      "prior": 0.00165,
      "label": 0,
      "probability": 0.00016224017356852123
    },
    {
      "cve": "CVE-2021-38533",
      "epss": 0.00054,
      "prior": 0.00054,
      "label": 0,
      "probability": 0.00014412292521885715
    },
    {
      "cve": "CVE-1999-1560",
      "epss": 0.00045,
      "prior": 0.00045,
      "label": 0,
      "probability": 0.0001413653681840679
    },
    {
      "cve": "CVE-2017-3541",
      "epss": 0.00164,
      "prior": 0.00164,
      "label": 0,
      "probability": 0.00016213558418265282
    },
    {
      "cve": "CVE-2018-16436",
      "epss": 0.00131,
      "prior": 0.00123,
      "label": 0,
      "probability": 0.00015832859273235255
    },
    {
      "cve": "CVE-2018-6994",
      "epss": 0.00241,
      "prior": 0.00241,
      "label": 0,
      "probability": 0.00016889560237244643
    },
    {
      "cve": "CVE-2023-5020",
      "epss": 0.00063,
      "prior": 0.00063,
      "label": 0,
      "probability": 0.00014649654010298884
    },
    {
      "cve": "CVE-2008-3257",
      "epss": 0.93269,
      "prior": 0.93269,
      "label": 0,
      "probability": 0.00042230743828338546
    },
    {
      "cve": "CVE-2014-3661",
      "epss": 0.00241,
      "prior": 0.00241,
      "label": 0,
      "probability": 0.00016889560237244643
    },
    {
      "cve": "CVE-2019-19864",
      "epss": 0.00241,
      "prior": 0.00241,
      "label": 0,
      "probability": 0.00016889560237244643
    },
    {
      "cve": "CVE-2006-3255",
      "epss": 0.00501,
      "prior": 0.00501,
      "label": 0,
      "probability": 0.0001825563306886117
    },
    {
      "cve": "CVE-2008-4187",
      "epss": 0.01026,
      "prior": 0.01139,
      "label": 0,
      "probability": 0.00019704208837952397
    },
    {
      "cve": "CVE-2016-8407",
      "epss": 0.00055,
      "prior": 0.00055,
      "label": 0,
      "probability": 0.0001444034261882989
    },
    {
      "cve": "CVE-2020-8401",
      "epss": 0.00241,
      "prior": 0.00241,
      "label": 0,
      "probability": 0.00016889560237244643
    },
    {
      "cve": "CVE-2021-32783",
      "epss": 0.00097,
      "prior": 0.00097,
      "label": 0,
      "probability": 0.00015335335044340436
    },
    {
      "cve": "CVE-2017-18739",
      "epss": 0.00079,
      "prior": 0.00079,
      "label": 0,
      "probability": 0.00015005275352045853
    },
    {
      "cve": "CVE-2013-3050",
      "epss": 0.00182,
      "prior": 0.00182,
      "label": 0,
      "probability": 0.0001639368093442914
    },
    {
      "cve": "CVE-2023-28327",
      "epss": 0.00042,
      "prior": 0.00042,
      "label": 0,
      "probability": 0.00014033574619965933
    },
    {
      "cve": "CVE-2023-5172",
      "epss": 0.00068,
      "prior": 0.00068,
      "label": 0,
      "probability": 0.00014768705707482606
    },
    {
      "cve": "CVE-2008-5819",
      "epss": 0.00861,
      "prior": 0.00861,
      "label": 0,
      "probability": 0.0001934052662727608
    },
    {
      "cve": "CVE-2011-4899",
      "epss": 0.03157,
      "prior": 0.03118,
      "label": 0,
      "probability": 0.00022248912490684225
    },
    {
      "cve": "CVE-2014-1883",
      "epss": 0.01754,
      "prior": 0.01754,
      "label": 0,
      "probability": 0.00020874246267984454
    },
    {
      "cve": "CVE-2007-1152",
      "epss": 0.00716,
      "prior": 0.00716,
      "label": 0,
      "probability": 0.0001896353658291579
    },
    {
      "cve": "CVE-2004-1505",
      "epss": 0.01382,
      "prior": 0.01382,
      "label": 0,
      "probability": 0.00020345761976074117
    },
    {
      "cve": "CVE-2008-1177",
      "epss": 0.00125,
      "prior": 0.00125,
      "label": 0,
      "probability": 0.00015753262053130057
    },
    {
      "cve": "CVE-2012-0077",
      "epss": 0.00214,
      "prior": 0.00214,
      "label": 0,
      "probability": 0.00016677880293837878
    },
    {
      "cve": "CVE-2022-44194",
      "epss": 0.00143,
      "prior": 0.00143,
      "label": 0,
      "probability": 0.0001597962012232044
    },
    {
      "cve": "CVE-2004-1457",
      "epss": 0.02397,
      "prior": 0.02397,
      "label": 0,
      "probability": 0.0002159120825667414
    },
    {
      "cve": "CVE-2023-25654",
      "epss": 0.01414,
      "prior": 0.01375,
      "label": 0,
      "probability": 0.00020396471516065986
    },
    {
      "cve": "CVE-2018-18985",
      "epss": 0.00061,
      "prior": 0.00061,
      "label": 0,
      "probability": 0.00014599655597641634
    },
    {
      "cve": "CVE-2012-0430",
      "epss": 0.00304,
      "prior": 0.00304,
      "label": 0,
      "probability": 0.00017311255741279477
    },
    {
      "cve": "CVE-2023-0141",
      "epss": 0.0016,
      "prior": 0.0016,
      "label": 0,
      "probability": 0.00016171145346006497
    },
    {
      "cve": "CVE-2010-2441",
      "epss": 0.00497,
      "prior": 0.00497,
      "label": 0,
      "probability": 0.00018240064240070535
    },
    {
      "cve": "CVE-2016-6253",
      "epss": 0.0009,
      "prior": 0.0009,
      "label": 0,
      "probability": 0.00015214055198341724
    },
    {
      "cve": "CVE-2012-3154",
      "epss": 0.00108,
      "prior": 0.00108,
      "label": 0,
      "probability": 0.000155109744192258
    },
    {
      "cve": "CVE-2021-3571",
      "epss": 0.00293,
      "prior": 0.00293,
      "label": 0,
      "probability": 0.00017243618073188726
    },
    {
      "cve": "CVE-2009-3659",
      "epss": 0.00107,
      "prior": 0.00107,
      "label": 0,
      "probability": 0.00015495684379027798
    },
    {
      "cve": "CVE-1999-0724",
      "epss": 0.00042,
      "prior": 0.00042,
      "label": 0,
      "probability": 0.00014033574619965933
    },
    {
      "cve": "CVE-2023-32257",
      "epss": 0.00369,
      "prior": 0.00524,
      "label": 0,
      "probability": 0.00017664642099672202
    },
    {
      "cve": "CVE-2023-31095",
      "epss": 0.00046,
      "prior": 0.00046,
      "label": 0,
      "probability": 0.00014169496295768507
    },
    {
      "cve": "CVE-2017-2035",
      "epss": 0.00241,
      "prior": 0.00241,
      "label": 0,
      "probability": 0.00016889560237244643
    },
    {
      "cve": "CVE-2023-0133",
      "epss": 0.00131,
      "prior": 0.00131,
      "label": 0,
      "probability": 0.00015831776240511023
    },
    {
      "cve": "CVE-2020-28931",
      "epss": 0.00177,
      "prior": 0.00165,
      "label": 0,
      "probability": 0.0001634654714399195
    },
    {
      "cve": "CVE-2006-2400",
      "epss": 0.06957,
      "prior": 0.06957,
      "label": 0,
      "probability": 0.0002429306989215339
    },
    {
      "cve": "CVE-2020-9351",
      "epss": 0.0015,
      "prior": 0.0015,
      "label": 0,
      "probability": 0.0001606082215255379
    },
    {
      "cve": "CVE-2018-14268",
      "epss": 0.00666,
      "prior": 0.00666,
      "label": 0,
      "probability": 0.0001881770790580656
    },
    {
      "cve": "CVE-2020-21667",
      "epss": 0.00091,
      "prior": 0.00091,
      "label": 0,
      "probability": 0.00015231886027264758
    },
    {
      "cve": "CVE-2021-32931",
      "epss": 0.00198,
      "prior": 0.00197,
      "label": 0,
      "probability": 0.00016540998338529156
    },
    {
      "cve": "CVE-2016-9860",
      "epss": 0.00292,
      "prior": 0.00292,
      "label": 0,
      "probability": 0.0001723735754998452
    },
    {
      "cve": "CVE-2022-4397",
      "epss": 0.00083,
      "prior": 0.00083,
      "label": 0,
      "probability": 0.00015084037996839275
    },
    {
      "cve": "CVE-2012-5347",
      "epss": 0.27968,
      "prior": 0.27968,
      "label": 0,
      "probability": 0.00028922722595245887
    },
    {
      "cve": "CVE-2012-6605",
      "epss": 0.00289,
      "prior": 0.00289,
      "label": 0,
      "probability": 0.00017218460701896892
    },
    {
      "cve": "CVE-2020-9247",
      "epss": 0.00109,
      "prior": 0.00109,
      "label": 0,
      "probability": 0.00015526138564099398
    },
    {
      "cve": "CVE-2021-3984",
      "epss": 0.00102,
      "prior": 0.00102,
      "label": 0,
      "probability": 0.00015417265215696713
    },
    {
      "cve": "CVE-2017-3527",
      "epss": 0.00156,
      "prior": 0.00156,
      "label": 0,
      "probability": 0.00016127775323691496
    },
    {
      "cve": "CVE-2002-0810",
      "epss": 0.00675,
      "prior": 0.00675,
      "label": 0,
      "probability": 0.00018844657791778962
    },
    {
      "cve": "CVE-2023-0029",
      "epss": 0.00088,
      "prior": 0.00088,
      "label": 0,
      "probability": 0.00015177856246192148
    },
    {
      "cve": "CVE-2019-0698",
      "epss": 0.90175,
      "prior": 0.90175,
      "label": 0,
      "probability": 0.00040428399036685045
    },
    {
      "cve": "CVE-2012-3594",
      "epss": 0.05653,
      "prior": 0.05653,
      "label": 0,
      "probability": 0.00023729927496695606
    },
    {
      "cve": "CVE-2006-4503",
      "epss": 0.00657,
      "prior": 0.00657,
      "label": 0,
      "probability": 0.00018790433136760777
    },
    {
      "cve": "CVE-2016-1632",
      "epss": 0.01066,
      "prior": 0.01066,
      "label": 0,
      "probability": 0.00019787290962295116
    },
    {
      "cve": "CVE-2013-1262",
      "epss": 0.00045,
      "prior": 0.00045,
      "label": 0,
      "probability": 0.0001413653681840679
    },
    {
      "cve": "CVE-2021-37662",
      "epss": 0.00044,
      "prior": 0.00044,
      "label": 0,
      "probability": 0.0001410291621082985
    },
    {
      "cve": "CVE-2003-0946",
      "epss": 0.01367,
      "prior": 0.01352,
      "label": 0,
      "probability": 0.00020322180730674366
    },
    {
      "cve": "CVE-2016-8671",
      "epss": 0.00267,
      "prior": 0.00267,
      "label": 0,
      "probability": 0.00017074283188483355
    },
    {
      "cve": "CVE-2012-1868",
      "epss": 0.00047,
      "prior": 0.00047,
      "label": 0,
      "probability": 0.00014201821607947402
    }
  ],
  "sample_note": "Illustrative selection: 50 highest scores, all positives and 100 hash-ranked CVEs. Not representative.",
  "protocol": "Fit on train only; choose F1 thresholds on validation only; report held-out test. CVEs can recur across dates.",
  "limits": "KEV addition is a sparse, delayed proxy, not exploitation ground truth or an enterprise asset risk probability."
};
