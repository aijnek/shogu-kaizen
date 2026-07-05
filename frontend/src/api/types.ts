// バックエンドAPIの型定義（backend/app/models と対応）

export interface Facility {
  id?: number;
  name: string;
  facility_number: string;
  prefecture: string;
  municipality: string;
  region_category: string;
  founder: string;
  operator_name: string;
  representative: string;
  capacity: number;
  has_branch: boolean;
  branch_capacity: number;
}

export interface ApplicationPlan {
  id?: number;
  facility_id: number;
  fiscal_year: number;
  status: string;
  application_date: string | null;
  career_path_ok: boolean;
  apply_kubun2: boolean;
  apply_kubun3: boolean;
  prev_kubun2_applied: boolean;
  prev_kubun3_applied: boolean;
  improvement_start_month: number;
  improvement_months: number;
  has_standard_time: boolean;
  has_chief_addition: boolean;
  has_clerical_addition: boolean;
  has_holiday_addition: boolean;
  has_nutrition_a: boolean;
  team_childcare_persons: number;
  kaizen_4yo: boolean;
  kaizen_3yo: boolean;
  man3_taiou: boolean;
  kaizen_1yo: boolean;
  holiday_children_annual: number;
  trained_fukushunin: number;
  trained_leader: number;
  trained_encho: number;
  generated_at?: string | null;
}

export interface Staff {
  id?: number;
  plan_id?: number;
  name: string;
  job_title: string;
  is_fulltime: boolean;
  hire_ym: string;
  prior_experience_months: number;
  qualification_ym: string;
}

export interface ChildrenEstimate {
  id?: number;
  plan_id?: number;
  site: 'main' | 'branch';
  age_group: string;
  time_category: '標準' | '短時間';
  month: number;
  count: number;
  is_actual: boolean;
}

export interface ValidationIssue {
  step: number;
  field: string;
  message: string;
}

export interface SiteStaffing {
  by_age: Record<string, number>;
  subtotal: number;
  additions: Record<string, number>;
  capacity_addition: number;
  total: number;
}

export interface Calculation {
  experience: { staff_count: number; total_months: number; average_years: number };
  rates: { a: number; b: number };
  forms: string[];
  staffing?: {
    main: SiteStaffing;
    branch: SiteStaffing | null;
    combined_total: number;
    persons_a_calc: number;
    persons_b_calc: number;
  };
  kubun3?: {
    persons_a_used: number;
    persons_b_used: number;
    amount_a: number;
    amount_b: number;
    total: number;
  };
  kubun2?: {
    total: number;
    items: {
      label: string;
      coefficient: number;
      rate_points: number;
      quantity: number;
      months: number;
      amount: number;
    }[];
  };
}
