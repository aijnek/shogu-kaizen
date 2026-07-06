import {
  Alert,
  Button,
  Card,
  Group,
  Radio,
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

const yesNo = (v: boolean) => (v ? 'yes' : 'no');

export function RouteStep({ state, update, guard, onNext, onBack }: Props) {
  const [form, setForm] = useState(state.plan);
  const set = (key: keyof typeof form, value: unknown) =>
    setForm((f) => ({ ...f, [key]: value }));

  const save = () =>
    guard(async () => {
      const saved = await api.updatePlan(state.plan.id!, form);
      update({ plan: saved });
      onNext();
    });

  const simplified = form.prev_kubun2_applied || form.prev_kubun3_applied;

  return (
    <Stack>
      <Card withBorder padding="lg">
        <Title order={4} mb="xs">
          申請の内容
        </Title>
        <Text size="sm" c="dimmed" mb="lg">
          いくつかの質問に答えると、提出が必要な様式を自動で判断します。
        </Text>

        <Stack gap="lg">
          <Radio.Group
            label="キャリアパス要件（職位・職責に応じた賃金体系の整備と、資質向上の研修計画）を満たしていますか？"
            description="満たしている場合、加算率の「基礎分」が満額になります。満たしていない場合も申請はできますが加算率が下がります。"
            value={yesNo(form.career_path_ok)}
            onChange={(v) => set('career_path_ok', v === 'yes')}
          >
            <Group mt="xs">
              <Radio value="yes" label="満たしている（適）" />
              <Radio value="no" label="満たしていない（否）" />
            </Group>
          </Radio.Group>

          <Radio.Group
            label="区分2「賃金改善分」を申請しますか？"
            description="職員の賃金改善（ベースアップ等）に充てる加算です。ほとんどの施設が申請します。"
            value={yesNo(form.apply_kubun2)}
            onChange={(v) => set('apply_kubun2', v === 'yes')}
          >
            <Group mt="xs">
              <Radio value="yes" label="申請する" />
              <Radio value="no" label="申請しない" />
            </Group>
          </Radio.Group>

          <Radio.Group
            label="区分3「質の向上分」を申請しますか？"
            description="研修を修了した副主任保育士等（月額4万円）・職務分野別リーダー等（月額5千円）への上乗せ加算です。"
            value={yesNo(form.apply_kubun3)}
            onChange={(v) => set('apply_kubun3', v === 'yes')}
          >
            <Group mt="xs">
              <Radio value="yes" label="申請する" />
              <Radio value="no" label="申請しない" />
            </Group>
          </Radio.Group>

          <Radio.Group
            label="前年度（令和7年度）に区分2または区分3の適用を受けていましたか？"
            description="受けていた場合は「誓約書（様式5）」の提出だけで済み、賃金改善計画書（様式4）を省略できます。"
            value={yesNo(form.prev_kubun2_applied)}
            onChange={(v) => {
              set('prev_kubun2_applied', v === 'yes');
              set('prev_kubun3_applied', v === 'yes');
            }}
          >
            <Group mt="xs">
              <Radio value="yes" label="受けていた" />
              <Radio value="no" label="受けていない（新規申請）" />
            </Group>
          </Radio.Group>
        </Stack>
      </Card>

      <Alert color={simplified ? 'teal' : 'yellow'} variant="light">
        {simplified ? (
          <>
            <b>簡素化ルート（誓約書方式）で申請できます。</b>
            提出書類: 様式1（加算率認定）{!form.apply_kubun3 && '・様式2（キャリアパス要件）'}
            {form.apply_kubun3 && '・様式3（加算人数認定）'}・様式5（誓約書）
          </>
        ) : (
          <>
            <b>新規申請ルートで申請できます。</b>
            提出書類: 様式1（加算率認定）
            {!form.apply_kubun3 && '・様式2（キャリアパス要件）'}
            {form.apply_kubun3 && '・様式3（加算人数認定）'}
            ・様式4（賃金改善計画書）・別添1（職員別明細）
            {form.apply_kubun2 && '（配分がある場合は別添2）'}
          </>
        )}
      </Alert>

      <Group justify="space-between">
        <Button variant="default" onClick={onBack}>
          戻る
        </Button>
        <Button onClick={save}>保存して次へ</Button>
      </Group>
    </Stack>
  );
}
