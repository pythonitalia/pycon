import { Base } from "../shared/base";
import { DjangoAdminLayout } from "../shared/django-admin-layout";
import { useAdminTheme } from "../shared/use-admin-theme";
import { ReviewNav } from "./nav";

type Props = {
  args: Record<string, any>;
  children: React.ReactNode;
};

export const ReviewLayout = ({ args, children }: Props) => {
  const appearance = useAdminTheme();

  return (
    <Base appearance={appearance} args={args}>
      <DjangoAdminLayout>
        <ReviewNav />
        {children}
      </DjangoAdminLayout>
    </Base>
  );
};
