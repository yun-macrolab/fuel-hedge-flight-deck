// 이륙 전 체크리스트: 팀 조사 H(회계·규제·실행 팩트시트)에서 공개 근거가 있는 문장만 옮겼다. 회사 내부 사정은 다루지 않는다.

export interface CheckItem {
  text: string
  source: { label: string; url: string }
}

export interface CheckGroup {
  group: "회계" | "규제" | "실행 절차"
  items: CheckItem[]
}

const IFRS9 = "https://www.ifrs.org/content/dam/ifrs/publications/html-standards/english/2026/issued/ifrs9.html"
const LAW = "https://www.law.go.kr/법령/자본시장과금융투자업에관한법률"
const DECREE = "https://www.law.go.kr/법령/자본시장과금융투자업에관한법률시행령"

export const CHECKLIST: CheckGroup[] = [
  {
    group: "회계",
    items: [
      {
        text: "위험회피수단은 원칙적으로 옵션 전체로 지정하지만, 예외로 내재가치와 시간가치를 나눠 내재가치 변동만 지정할 수 있다.",
        source: { label: "K-IFRS 1109·IFRS 9 문단 6.2.4(a)", url: IFRS9 },
      },
      {
        text: "내재가치만 지정하면 시간가치 변동은 기타포괄손익(OCI)에 쌓였다가, 대상이 연료 매입(거래 관련)이면 매입한 연료 원가에 포함된다.",
        source: { label: "문단 6.5.15·B6.5.29", url: IFRS9 },
      },
      {
        text: "위험회피 시작 때 위험관리 목적·전략, 수단과 대상, 효과성 평가 방법을 문서로 지정해야 하고, 예상 연료 매입은 발생가능성이 매우 높아야 한다.",
        source: { label: "문단 6.4.1·6.3.3", url: IFRS9 },
      },
      {
        text: "한국 기준서 원문(K-IFRS 제1109호 금융상품)은 한국회계기준원 시행 기준 목록에서 받는다. 문단 번호는 IFRS 9와 같다.",
        source: { label: "한국회계기준원", url: "https://www.kasb.or.kr/front/board/ingAccountingList.do" },
      },
    ],
  },
  {
    group: "규제",
    items: [
      {
        text: "주권상장법인은 장외파생상품 거래에서 '전문투자자 대우'를 서면으로 통지하지 않으면 일반투자자로 거래한다.",
        source: { label: "자본시장법 제9조 ⑤ 4호", url: LAW },
      },
      {
        text: "일반투자자와의 장외파생상품 거래는 위험회피 목적일 때만 할 수 있고, 금융회사는 회피하려는 위험의 종류·금액을 확인해 보관한다.",
        source: { label: "자본시장법 제166조의2 ① 1호", url: LAW },
      },
      {
        text: "위험회피 목적의 요건: 위험회피대상(예상 연료 매입)을 보유하거나 보유할 예정이고, 계약 기간 중 파생상품 손익이 대상의 손익 범위를 넘지 않을 것. 콜 명목을 예상 구매량 이내로 두는 것이 일반적인 충족 방식이고, 최종 확인은 거래 금융회사가 한다.",
        source: { label: "시행령 제186조의2", url: DECREE },
      },
      {
        text: "풋을 파는 B안은 수요가 크게 꺾여 연료 구매가 줄면 풋 지급이 대상 손익 범위를 넘을 위험이 있다. 명목을 그 달 확정 소비 이내로 줄이는 조항을 검토할 만하다(팀 모델 v4c의 수요 급감 스트레스).",
        source: { label: "시행령 제186조의2 제2호", url: DECREE },
      },
      {
        text: "비청산 장외파생상품 증거금 교환 제도는 일정 규모 이상의 금융회사가 대상이고 일반 회사는 빠진다.",
        source: { label: "금융위원회·금융감독원 보도자료(2019-08-07)", url: "https://www.fsc.go.kr/no010101/73823" },
      },
    ],
  },
  {
    group: "실행 절차",
    items: [
      {
        text: "KYC: 법인 서류·재무제표·투자자 구분을 확인한다. 고객 확인이 끝나야 계약서 협상이 시작된다.",
        source: { label: "ISDA 담보 실무 지침(2025)", url: "https://www.isda.org/a/BpBgE/Best-Practices-for-the-OTC-Derivatives-Collateral-Process-Updated-101525.pdf" },
      },
      {
        text: "신용한도: 콜 매입은 프리미엄을 내면 매수자 의무가 끝나 상대 금융회사에 신용 노출이 없다. 풋을 파는 B안은 최대 지급액만큼 신용한도가 필요하다.",
        source: { label: "cf.com 기업 헤지 가이드(옵션 매수자의 신용 노출)", url: "https://cf.com/insights/fx-choosing-different-hedging-strategies-and-when-to-opt-for-an-option" },
      },
      {
        text: "기본계약: ISDA 2002 Master Agreement 또는 국내 은행·증권사의 「장외파생상품거래 기본계약서」(일반상품 기초 포함)를 맺는다.",
        source: { label: "하나은행 장외파생상품거래 기본계약서", url: "https://image.kebhana.com/cont/download/menu/menu08/notice_211001_01.pdf" },
      },
      {
        text: "내규·이사회 등 회사 절차: 헤지 목적·대상·비율 상한·상품 범위·상대방 한도·보고 체계를 내규로 정하고 회사 절차에 따라 승인받는다. 위험회피회계를 쓰려면 같은 내용을 시작 시점에 문서로 남겨야 한다(기준서 요건은 문서화).",
        source: { label: "IFRS 9 문단 6.4.1(b)", url: IFRS9 },
      },
      {
        text: "체결과 확인: 전화·메신저로 조건을 합의하면 거래가 성립하고, 거래확인서에 평균가격 정산 조건(2005 ISDA Commodity Definitions 용어)을 적는다.",
        source: { label: "ISDA 문서 목록(2005 ISDA Commodity Definitions 등)", url: "https://www.isda.org/category/documentation/" },
      },
      {
        text: "일정: 콜 매입만이면 내부 준비를 포함해 약 6~12주로 가정한다. ISDA 조사에 따르면 기본계약 협상만 수 주에서 수 개월이 걸린다.",
        source: { label: "ISDA Document Negotiation Survey", url: "https://isda.org/a/Ps8gE/ISDA-Document-Negotiation-Survey.pdf" },
      },
    ],
  },
]
