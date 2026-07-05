import {
  Button,
  Card,
  Checkbox,
  Divider,
  Group,
  NumberInput,
  Stack,
  Text,
  Title,
} from '@mantine/core';
import { useState } from 'react';
import { api } from '../api/client';
import type { WizardState } from '../App';

interface Props {
  state: WizardState;
  update: (p: Partial<WizardState>) => void;
  guard: (fn: () => Promise<void>) => Promise<void>;
  onNext: () => void;
  onBack: () => void;
}

export function AdditionsStep({ state, update, guard, onNext, onBack }: Props) {
  const [form, setForm] = useState(state.plan);
  const set = (key: keyof typeof form, value: unknown) =>
    setForm((f) => ({ ...f, [key]: value }));

  const save = () =>
    guard(async () => {
      const saved = await api.updatePlan(state.plan.id!, form);
      update({ plan: saved });
      onNext();
    });

  return (
    <Stack>
      <Card withBorder padding="lg">
        <Title order={4} mb="xs">
          各種加算の適用状況
        </Title>
        <Text size="sm" c="dimmed" mb="md">
          公定価格で受けている（受ける予定の）加算にチェックしてください。
          区分3の「基礎となる職員数」と加算率(c)の計算に影響します。
        </Text>

        <Stack gap="sm">
          <Checkbox
            label="保育標準時間認定の子どもがいる"
            description="基礎職員数に +1.4人"
            checked={form.has_standard_time}
            onChange={(e) => set('has_standard_time', e.currentTarget.checked)}
          />
          <Checkbox
            label="主任保育士専任加算"
            description="基礎職員数に +1.0人"
            checked={form.has_chief_addition}
            onChange={(e) => set('has_chief_addition', e.currentTarget.checked)}
          />
          <Checkbox
            label="事務職員雇上費加算"
            description="基礎職員数に +0.3人"
            checked={form.has_clerical_addition}
            onChange={(e) => set('has_clerical_addition', e.currentTarget.checked)}
          />
          <Checkbox
            label="休日保育加算"
            description="基礎職員数に +0.5人"
            checked={form.has_holiday_addition}
            onChange={(e) => set('has_holiday_addition', e.currentTarget.checked)}
          />
          {form.has_holiday_addition && (
            <NumberInput
              label="休日保育の年間延べ利用子ども数（見込）"
              description="加算単価の区分（〜210人／211〜279人…）の判定に使います"
              value={form.holiday_children_annual || ''}
              onChange={(v) => set('holiday_children_annual', Number(v) || 0)}
              min={0}
              w={320}
              ml="lg"
            />
          )}
          <Checkbox
            label="栄養管理加算（A: 栄養士を配置）"
            description="基礎職員数に +0.6人"
            checked={form.has_nutrition_a}
            onChange={(e) => set('has_nutrition_a', e.currentTarget.checked)}
          />
          <Group align="end" gap="sm">
            <Checkbox
              label="チーム保育推進加算"
              description="加配人数分を基礎職員数に加えます"
              checked={form.team_childcare_persons > 0}
              onChange={(e) => set('team_childcare_persons', e.currentTarget.checked ? 1 : 0)}
            />
            {form.team_childcare_persons > 0 && (
              <NumberInput
                label="加配人数"
                value={form.team_childcare_persons}
                onChange={(v) => set('team_childcare_persons', Number(v) || 1)}
                min={1}
                max={10}
                w={120}
              />
            )}
          </Group>

          <Divider label="配置改善加算（職員配置の充実）" labelPosition="left" my="xs" />
          <Checkbox
            label="3歳児配置改善加算（20:1 → 15:1）"
            checked={form.kaizen_3yo}
            onChange={(e) => set('kaizen_3yo', e.currentTarget.checked)}
          />
          <Checkbox
            label="4歳以上児配置改善加算（30:1 → 25:1）"
            checked={form.kaizen_4yo}
            onChange={(e) => set('kaizen_4yo', e.currentTarget.checked)}
          />
          <Checkbox
            label="1歳児配置改善加算（6:1 → 5:1）"
            checked={form.kaizen_1yo}
            onChange={(e) => set('kaizen_1yo', e.currentTarget.checked)}
          />
        </Stack>
      </Card>

      {form.apply_kubun3 && (
        <Card withBorder padding="lg">
          <Title order={5} mb="xs">
            区分3: 研修修了者数（令和8年4月1日時点）
          </Title>
          <Text size="sm" c="dimmed" mb="md">
            発令（職務命令）を受け、必要な研修を修了している職員の人数を入力してください。
            副主任保育士等は「マネジメント研修＋専門3分野以上」、職務分野別リーダー等は「担当分野を含む1分野以上」の修了が必要です。
          </Text>
          <Group>
            <NumberInput
              label="ⅰ 副主任保育士・専門リーダー等"
              description="経験概ね7年以上（人数A）"
              value={form.trained_fukushunin}
              onChange={(v) => set('trained_fukushunin', Number(v) || 0)}
              min={0}
              w={240}
            />
            <NumberInput
              label="ⅱ 職務分野別リーダー等"
              description="経験概ね3年以上（人数B）"
              value={form.trained_leader}
              onChange={(v) => set('trained_leader', Number(v) || 0)}
              min={0}
              w={240}
            />
            <NumberInput
              label="ⅲ 園長・主任保育士等"
              description="研修修了者に限る（人数A扱い）"
              value={form.trained_encho}
              onChange={(v) => set('trained_encho', Number(v) || 0)}
              min={0}
              w={240}
            />
          </Group>
        </Card>
      )}

      <Group justify="space-between">
        <Button variant="default" onClick={onBack}>
          戻る
        </Button>
        <Button onClick={save}>保存して次へ</Button>
      </Group>
    </Stack>
  );
}
