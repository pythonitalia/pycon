import { Button } from "@radix-ui/themes";

type Props = {
  disabled?: boolean;
  onClick: () => void;
};

export const PreviousButton = ({ disabled = false, onClick }: Props) => (
  <Button variant="soft" color="gray" disabled={disabled} onClick={onClick}>
    ← Previous
  </Button>
);
