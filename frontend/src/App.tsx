import { Alert, Container, Group, Stepper, Text, Title } from '@mantine/core';
import { useState } from 'react';
import type { ApplicationPlan, Facility } from './api/types';
import { StartStep } from './steps/StartStep';
import { FacilityStep } from './steps/FacilityStep';
import { RouteStep } from './steps/RouteStep';
import { StaffStep } from './steps/StaffStep';
import { ChildrenStep } from './steps/ChildrenStep';
import { AdditionsStep } from './steps/AdditionsStep';
import { WageStep } from './steps/WageStep';
import { ConfirmStep } from './steps/ConfirmStep';

export interface WizardState {
  facility: Facility;
  plan: ApplicationPlan;
}

export default function App() {
  const [step, setStep] = useState(0);
  const [state, setState] = useState<WizardState | null>(null);
  const [error, setError] = useState<string | null>(null);

  const update = (partial: Partial<WizardState>) =>
    setState((prev) => (prev ? { ...prev, ...partial } : prev));

  const guard = async (fn: () => Promise<void>) => {
    setError(null);
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  return (
    <Container size="lg" py="xl">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2}>処遇改善等加算 申請書作成システム</Title>
          <Text c="dimmed" size="sm">
            保育所向け ・ 必要な情報を順番に入力すると、提出用の様式Excel（様式1〜5）ができあがります
          </Text>
        </div>
        {state && (
          <Text size="sm" c="dimmed">
            {state.facility.name || '（施設名未入力）'} ／ 令和{state.plan.fiscal_year - 2018}年度
          </Text>
        )}
      </Group>

      {error && (
        <Alert color="red" title="エラー" mb="md" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {step === 0 || !state ? (
        <StartStep
          onStarted={(s) => {
            setState(s);
            setStep(1);
          }}
        />
      ) : (
        (() => {
          // 新規申請（前年度適用なし）では賃金改善計画（様式4群）ステップが入る
          const fullRoute =
            (state.plan.apply_kubun2 || state.plan.apply_kubun3) &&
            !(state.plan.prev_kubun2_applied || state.plan.prev_kubun3_applied);
          const confirmStep = fullRoute ? 7 : 6;
          const afterAdditions = fullRoute ? 6 : confirmStep;
          return (
            <>
              <Stepper active={step - 1} onStepClick={(i) => setStep(i + 1)} size="sm" mb="xl">
                <Stepper.Step label="施設情報" description="施設の基本情報" />
                <Stepper.Step label="申請の内容" description="加算区分の選択" />
                <Stepper.Step label="職員名簿" description="経験年数の算定" />
                <Stepper.Step label="児童数見込" description="毎月の児童数" />
                <Stepper.Step label="加算の適用" description="各種加算の状況" />
                {fullRoute && <Stepper.Step label="賃金改善計画" description="職員別の改善額" />}
                <Stepper.Step label="確認・作成" description="Excelダウンロード" />
              </Stepper>

              {step === 1 && (
                <FacilityStep state={state} update={update} guard={guard} onNext={() => setStep(2)} />
              )}
              {step === 2 && (
                <RouteStep
                  state={state}
                  update={update}
                  guard={guard}
                  onNext={() => setStep(3)}
                  onBack={() => setStep(1)}
                />
              )}
              {step === 3 && (
                <StaffStep state={state} guard={guard} onNext={() => setStep(4)} onBack={() => setStep(2)} />
              )}
              {step === 4 && (
                <ChildrenStep state={state} guard={guard} onNext={() => setStep(5)} onBack={() => setStep(3)} />
              )}
              {step === 5 && (
                <AdditionsStep
                  state={state}
                  update={update}
                  guard={guard}
                  onNext={() => setStep(afterAdditions)}
                  onBack={() => setStep(4)}
                />
              )}
              {step === 6 && fullRoute && (
                <WageStep
                  state={state}
                  update={update}
                  guard={guard}
                  onNext={() => setStep(confirmStep)}
                  onBack={() => setStep(5)}
                />
              )}
              {step === confirmStep && (
                <ConfirmStep
                  state={state}
                  guard={guard}
                  onBack={() => setStep(fullRoute ? 6 : 5)}
                />
              )}
            </>
          );
        })()
      )}
    </Container>
  );
}
