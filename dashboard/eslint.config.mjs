import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";
import unicorn from "eslint-plugin-unicorn";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores([
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    "src/lib/api-types.ts",
    "playwright-report/**",
    "test-results/**",
  ]),
  {
    plugins: { unicorn },
    rules: {
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/ban-ts-comment": "error",
      "@typescript-eslint/no-non-null-assertion": "error",
      "no-console": "error",
      "unicorn/filename-case": ["error", { case: "kebabCase", ignore: [/^\[[a-zA-Z]+\]$/] }],
      "no-restricted-syntax": [
        "error",
        {
          selector:
            "CallExpression[callee.property.name=/^(filter|reduce|reduceRight|forEach|flatMap)$/]",
          message: "Use a plain for loop instead of array pipelines.",
        },
        {
          selector:
            "CallExpression[callee.property.name='map']:not(JSXExpressionContainer > CallExpression)",
          message: ".map() is only allowed directly inside JSX.",
        },
      ],
    },
  },
]);

export default eslintConfig;
