import argparse

from scripts.manage import ROLES, run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", required=True)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()
    for role in ROLES:
        remote = f"{args.registry.rstrip('/')}/verdictops-{role}:{args.tag}"
        run(["docker", "tag", f"verdictops-{role}:{args.tag}", remote])
        run(["docker", "push", "--quiet", remote])


if __name__ == "__main__":
    main()
