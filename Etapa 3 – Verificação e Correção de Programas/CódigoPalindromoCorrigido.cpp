#include <iostream>

// === Função palindromo corrigida ===
void palindromo(int num)
{
    int origNum = num;
    int numInv = 0;
    int dig;

    while (num != 0) {
        dig = num % 10;
        numInv = numInv * 10 + dig;
        num /= 10;
    }

    if (origNum == numInv) {
        std::cout << origNum << " é um palíndromo." << std::endl;
    } else {
        std::cout << origNum << " não é um palíndromo." << std::endl;
    }
}

int main() {
    palindromo(12321);
    palindromo(12345);
    return 0;
}
